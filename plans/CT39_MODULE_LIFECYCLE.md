# CT39 Module lifecycle

## Status and phases

`accepted / module-lifecycle-slice-closed`. F08.1 authority/scope, finite implementation,
current/no-Git verification and independent review are complete. This slice has **zero
remaining items**. Local delivery is committed; push is not authorized. No previous
feasibility calls were rerun. Full Contract and Application remain unfinished.

## Authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member09 Scope, common governed-decision rule, Module content/installation,
purpose-specific admission and consistency cases; ADR-BP02R3-001-R1; member03 identity
and compatible-evolution boundaries; member00 canonical/lineage and member01 writer /
transaction boundaries; member04 current BP03 ownership; member08 immutable-current
and physical resource/fencing ownership. The launcher verifies the complete accepted
package. Existing CT09 and CT07/CT02 implementations are byte-pinned reuse inputs only.

Module Lifecycle Authority owns definitions, packages and lifecycle decisions. BP03
owns trust/provenance/signers, security/data/isolation and final authorization; admission
has its own BP02 owner. BP04 owns physical installation, cleanup, effects and fencing;
BP03R2 owns retained-data disposition. CT39 cannot issue those inputs. Formal admission
cannot become positive before its accepted Gate semantics/Contract are available
(member09 Formal Module Admission); formal installation and positive-use requests
therefore remain unresolved in this candidate even when a caller supplies a purported positive formal assertion.

## Scope and finite design

One protected Principal lineage, authenticated actor, environment, managed location and
Module identity. Definitions bind consumers, actual CT09-validated exact supplied
Port/Profile surfaces, host/Contract interfaces, explicit supported dependency revision
sets, scope, upgrade/migration/exit policy and security classification. Immutable package
versions bind exact definition, bounded inert file bytes/Digests/lengths, full dependency
metadata closure and distinct source/license/integrity/supply-chain refs. Presence and
optional signature references never confer authenticity or admission. No file is executed
or extracted. Dependency metadata is protected owner input, not dependency installation.

Requests bind exact actor/scope/environment/purpose/policy, operation, full payload,
idempotency and expected-current CAS. Definition successors and lifecycle intents also
bind the exact definition/installation predecessor, independently of the command head.
Current protected input cuts bind each exact
request and all subject bytes, with per-role immutable revisions and no rollback or
same-slot ambiguity. Missing/unknown/stale required inputs are unresolved, conclusive
negative inputs denied. Restricted-test admission and final operation authorization
remain separate. Every immutable admission source binds its exact package/Contract/
configuration; every provenance source binds its exact package (including transitive
source/signature/review refs). Their subjects cannot be rebound by a fresh input row.
Subject changes require a new current owner source; rollback cannot revive a stale one.
A protected exact fixture/purpose, inert-only byte/resource limits,
cleanup and reconciliation owners bind the positive synthetic test context. Every
decision/local successor/idempotency/publication intent commits
atomically in the finite in-memory oracle; publication is not transported.

Installation is a two-stage exact intent and BP04-result consumption. It cannot become
installed from package presence or an executor assertion. Enable is a separate current
installed/admission/security predicate. Disable narrows new use before physical drain.
Uninstall requires independent current cleanup authorization, BP04 cleanup/effect closure
and BP03R2 retained-data disposition. It binds the existing admission identity but does
not require revoked admission/trust to become positive merely to remove an installation.
Unknown effects reserve the managed location and block new operation identity/path reuse;
new protected results can reconcile only the same pending intent. Separately authorized
reconciliation consumes BP04 clear effects/cleanup and BP03R2 retained-data disposition
without requiring a revoked admission to become positive; it releases proven absence or
retains a proven unchanged old installation disabled, never installs or enables. The
pending fence must remain current; recovery after its loss needs a separate composition.
Upgrade/rollback bind old/new package, Contract and configuration revisions, migration, compatibility,
no-dual-writer cutover, an explicit rollback target and fresh fencing. Rollback consumes
fresh authority and never reactivates old trust or tokens. Negative decisions do not
silently mutate a previously installed package into successful lifecycle state.

All positive use is confined to the exact synthetic restricted-test purpose. Formal
installation and positive-use requests fail closed as unresolved. Installation and enablement are lifecycle predicates,
never Provider activation, code execution, final operation authorization, qualification,
Gate or production grants. Actual BP03/BP04 owner gateways and live completeness remain
protected input premises; rejection does not persist newly learned external knowledge.

## Reuse and alternatives

Reuse admitted JSON Schema/JCS and CT09 exact compound identity resolution plus CT02
lineage/actor checks. Package managers and deployment/workflow systems can stage bytes
or coordinate operations, but cannot define these Veronica owners/current predicates.
CT36 was inspected: its supported operations/affected-owner enum does not include Module
installation/uninstallation, and tool exit is not semantic completion. CT33 reuse proves
only its resource cleanup, not package-path or retained-data disposition. Neither is
relabelled as a Module outcome. Only the finite semantic oracle and inert package
encoding are new; no installer, SDK, dependency, service or infrastructure is selected.

## Non-goals

No Blueprint/upstream/tool/environment changes, actual package installation/execution,
full BP03/BP04 composition, formal admission issuance or positive formal chain, Provider
configuration/activation (F08.2), Skill lifecycle, public target selection, full Contract,
Application, distributed transactions, persistence or maturity claims.

## Ownership and paths

Main owns design/core/schema/catalog/launcher/integration/docs. A scoped implementation
agent may own tests/fixtures only, with ownership returned before integration. Independent
reviewers are read-only and create no child agents. Exact whitelist:

- STATUS.md
- plans/README.md
- plans/CT39_MODULE_LIFECYCLE.md
- plans/contract_foundation/CT39_REVIEW.md
- spec/contract/candidates/module_lifecycle_v1/README.md
- spec/contract/candidates/module_lifecycle_v1/ENCODING.md
- spec/contract/candidates/module_lifecycle_v1/catalog.json
- spec/contract/candidates/module_lifecycle_v1/run.py
- spec/contract/candidates/module_lifecycle_v1/validate_module_lifecycle.py
- spec/contract/candidates/module_lifecycle_v1/schemas/module_lifecycle.schema.json
- spec/contract/candidates/module_lifecycle_v1/tests/test_module_lifecycle_contract.py
- spec/contract/candidates/module_lifecycle_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct39-*` only.

## Verification

Physical no-symlink paths, exact whitelist, JSON/AST/local links and diff checks. Every
manual Python launch uses -I -S -B and the existing admitted Darwin arm64 tool closure.
Current and identical-byte no-Git isolated tests/fixtures plus unchanged CT09 regression.
Cases cover package byte/length/Digest/dependency closure and actual compound identity;
presence/signature non-grants; all lifecycle positive/denied/unresolved states; missing,
stale, conflicting, expired, cross-lineage and mixed-purpose/admission inputs; old/new
package/config/Contract drift; unknown effects and blocked reuse; disable-before-cleanup;
retained-data disposition; rollback with revoked trust/stale fence; exact retry and both
commit windows; corruption/multiple-head/strict numeric and lexical encoding. Independent
security/reliability and semantic reviews inspect exact committed candidates; findings
must close, and final combined evidence must match the delivered bytes.

## Acceptance results

Corrected current and identical-byte no-Git execution each passed **44 tests / 44
scenarios**; unchanged CT09 regression passed **63 tests**. All 389 committed runtime
files matched source/export before and after execution. Physical paths, exact whitelist,
JSON/AST, local links and diff checks passed. All commands ended and owned exports were
removed. The corrected immutable admission/provenance subject binding and explicit
definition/installation predecessors close the initial findings. Final independent
security/reliability and semantic reviews both report **0 Blocker / 0 Major / 0 Minor**;
no finding remains open. See [review](contract_foundation/CT39_REVIEW.md).

## Stop, rollback, deviations and risks

Stop affected work on input/authority/tool drift, unexpected edits, unverifiable current
source, invalid evidence or unresolved necessary review. Material changes update this
plan before implementation. Preserve a reviewable diff; rollback uses a new explicit
commit, never reset/history rewriting. No architecture deviation. This finite candidate
uses protected complete current inputs and local serialization, not authentication or
physical proof. Formal positive paths are intentionally unavailable under the current
upstream maturity. After CT39, independently index F08.2 Provider configuration and
activation under member09 / ADR-BP02R3-001-R1. Full Contract/Application remain unfinished.
