# CT24 Retention, hold and deletion

## Status and phases

`accepted / retention-hold-deletion-slice-closed`. Execution baseline is locked only
in task context. Local implementation, tests, independent reviews and commits are
authorized; push remains deferred.

1. Lock inputs and index the finite owner profile (complete).
2. Implement and validate policy, hold, retention, deletion, completion and adapters (complete).
3. Independent security/reliability and semantic reviews each concluded 0/0/0; local closeout complete.

## Authority and ownership

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member06 authority map, classification dependencies, Retention/hold/deletion
and boundary fixtures; ADR-BP03R2-003-R2; member00 lineage; member01 fact ownership;
member08 immutable current decisions, atomic publication and action revalidation.
CT23/CT22/CT15 and inherited CT02 are pinned executable dependencies, not architecture.

Data Lifecycle owns policy, hold, retention, semantic deletion and completion in
separate identity/successor chains. A deletion request is not a decision. Protected
BP04 observations describe physical results only; they never issue completion.
BP01/BP02 remain source/state owners, classification/privacy/handling and final
operation authorization remain distinct. No source or physical store is mutated.

## Scope, alternatives and finite encoding

Reuse admitted JSON Schema/JCS and actual CT23 privacy, CT22 classification/handling
and CT15 authorization. Store lifecycle/TTL and key-erasure mechanisms can execute
local changes but cannot establish cross-copy semantic completion or remaining-fact
causal integrity. General policy/workflow engines can evaluate/orchestrate inputs;
their results do not supply these Veronica authority bindings. Implement only the
bounded domain oracle and adapters missing from the pinned mechanisms; introduce
no dependency, service, datastore or framework selection.

A protected subject/context and complete current copy inventory enumerate separate
authoritative, Audit, RuntimeRecording, Artifact, cache, index, queue, backup,
derived, metadata, digest and key copies. Equal bytes do not merge copy identity.
The finite profile uses one principal owner, source cut and representation per
context. Every distinct source uses actual current CT22 classification and complete
ordered outputs; sensitive metadata, digests and keys have independent source refs.
Authenticity, inventory completeness and monotonic currentness remain protected
input assumptions, including after failed attempts; only successful transactions
commit anti-rollback knowledge. This preserves CT23's explicitly limited boundary.

An accepted governing profile fixes classes, required copy layers, retention mapping,
hold authority, deletion effect and permitted causal fields per copy. A protected
remaining-fact integrity assessment fixes the exact minimum fields, which must be
within that policy and cover every copy. There is no automatic permanent identity,
Digest, proof, key or payload retention. The fixture journal is not a production
retention implementation or a second authority over retained business data.

Policy, hold, retention, semantic deletion and completion keep distinct immutable
heads and expected-current predecessors. A shared lifecycle-owner current cut
serializes competing updates for one logical subject/purpose: hold/deletion races
cannot both win from the same cut. Hold has held/released/unresolved; retention has
retention-required/retention-not-required/unresolved; deletion has deletion-authorized/
deletion-denied/unresolved; completion has completed/incomplete/unresolved. Every
positive or explicit negative decision validates its exact required current inputs.
Unknown/partial inputs fail closed. Release or no-retention never authorizes deletion.

The directed adapter allows independent privacy/classification issuance, and gates
actual CT23 -> CT22 handling -> CT15 authorization/consumption for a same-principal
technical write with an owned current deletion-authorized decision. It binds exact
lifecycle/privacy contexts, operations, classes and handling identities, rechecks
at each boundary and rejects historical nested consumption as a fresh action.
Its successful fixture consumption is an immutable execution reference, not proof
of physical deletion. General cross-principal and other-action lifecycle integration
remain separate from this bounded deletion path.

Completion additionally requires current authorized deletion, that exact execution
reference, and verified BP04 observations covering every inventory copy and the
exact minimum causal fields actually remaining. Missing or
partial coverage, shared/unknown key scope, reachable/recoverable backup, unreachable
stores, unknown state and unconverged restore watermark cannot complete. A restore
check requires the current completed disposition to be replayed for the exact
inventory/watermark before declaring a fixture fenced; it never grants visibility
or recreates payload. New policy/hold/inventory/source/classification changes require
revalidation and invalidate stale decisions. No physical executor is implemented.

## Non-goals

No legal retention policy selection, real source authenticity, source/BP01 state
mutation, physical deletion/KMS/backup execution, live restore, durable transactions,
full cross-owner or cross-principal composition, new dependencies or tool changes,
Blueprint changes, network, installs, feasibility reruns, full Contract, Application,
platform Gate or production grant.

## Allowed paths and ownership

Main owns plan/schema/core/docs/integration. One test writer owns only the assigned
test and fixture files. Two non-implementing reviewers are read-only. No recursive
agents. Every manual Python launch uses `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT24_RETENTION_HOLD_AND_DELETION.md
- plans/contract_foundation/CT24_REVIEW.md
- spec/contract/candidates/lifecycle_v1/README.md
- spec/contract/candidates/lifecycle_v1/ENCODING.md
- spec/contract/candidates/lifecycle_v1/catalog.json
- spec/contract/candidates/lifecycle_v1/run.py
- spec/contract/candidates/lifecycle_v1/validate_lifecycle.py
- spec/contract/candidates/lifecycle_v1/schemas/lifecycle.schema.json
- spec/contract/candidates/lifecycle_v1/tests/test_lifecycle_contract.py
- spec/contract/candidates/lifecycle_v1/fixtures/cases.json

Owned temporary exports: `plans/contract_foundation/.checks/ct24-*`; remove at closeout.
All other tracked bytes remain unchanged.

## Validation, stopping and rollback

Test policy/source/lineage/currentness/identity/CAS/idempotency; every closed outcome;
hold/deletion and restore races; exact classification/output and copy coverage;
independent metadata/digest/key disposition; minimal causal fields and integrity;
partial stores, shared keys, backups and restoration; actual CT23/CT22/CT15 chain;
negative current-input checks; replay/recovery, nested atomic failure and bounds.
Run current and no-Git tests/fixtures, unchanged CT23 regression, exact path/byte/link
checks and git diff --check. Independent security/reliability and semantic reviews
inspect one exact committed candidate after writers stop. Authority gaps, material
scope/input drift, unsafe side effects, invalid evidence or open findings stop the
affected work; update this plan before changed scope. Preserve a reviewable diff;
committed repairs use new commits, never reset or rewrite history.

## Deviations and remaining risks

Current and no-Git each passed 29 tests and 20 scenarios on the reviewed source.
Unchanged CT23 passed 27 regression tests. Both independent reviews concluded 0/0/0,
with no open findings. All 269 source/export files matched before/after; the owned
export is removed and all test/reviewer processes exited. Main checked paths, links,
syntax, the exact allowed diff and git diff --check. Only the four ProjectControl
documents change at acceptance; reviewed source/tools remain unchanged. This slice
has zero remaining items. No scope/authority/dependency deviation remains.

Protected current inventory, policy, integrity and BP04 evidence completeness/authenticity are synthetic trust
premises. One-cut/representation and same-principal deletion composition do not
prove live storage coverage, durable failed-attempt freshness, real recovery or a
complete Contract/Application. Later owner integration must enforce these premises.

## Successor

The next separately planned slice is F05.4 Redaction and export under accepted r27
member06 and ADR-BP03R2-004-R2. Export Governance eligibility remains separate from
BP02 transformation/output and BP04 physical delivery. Full Contract composition,
Application and later maturity work are not closed by CT24.
