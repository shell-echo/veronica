# CT40 Provider configuration and activation

## Status and phases

`accepted / provider-configuration-activation-slice-closed`. Authority/scope, finite
implementation, combined current/no-Git verification and independent exact-candidate
security/reliability and semantic review are complete. This slice has **zero remaining
items**. Local delivery is committed; push is not authorized. Full Contract and Application
remain unfinished.

## Authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member09 Scope/common governed-decision rule, Provider configuration/activation,
restricted-test/formal admission and consistency cases; ADR-BP02R3-001-R1; member03
Provider identity/binding; member00 canonical/lineage rules; member01 writer/transaction
boundaries; member04 BP03 scope; member08 immutable-current, resource/Lease/fencing,
Provider convergence and capacity. The launcher verifies the complete accepted package.
CT10/CT09/CT07/CT02 and CT39 are byte-pinned reuse, not new architecture authority.

## Scope and owner boundaries

A finite Provider Lifecycle Authority oracle issues immutable configuration revisions,
configuration decisions, normalized instances and activation decisions in one protected
Principal scope/environment/purpose. Configuration binds actual CT10 definition/binding,
exact profiles, protected endpoint/transport references, finite typed non-secret settings,
protected Credential references with purpose and exact service or package deployment.
Binding configuration inputs and the new lifecycle configuration are distinct references:
there is no circular Digest binding or reinterpretation of CT10's opaque input references.

Configuration outcomes: active/inactive/denied/unresolved. Activation outcomes:
active/draining/inactive/denied/unresolved. Active configuration requires current BP03
inputs, independent purpose admission and either separately admitted service integration
or current enabled Module installation. Activation additionally binds configuration decision,
instance/resource, capacity, Lease/fence and exact predecessors. Fresh consumption checks
activation AND independent Dispatchability AND final operation authorization. It models a
bounded conjunction, does not issue either external decision or dispatch actual work.

Package consumption reconstructs the pinned CT39 protected transcript and consumes its
latest successful fresh consume decision, without calling Module.apply in the Provider
transaction. Exact package/Contract/module configuration, installation/enablement,
scope/environment/purpose/clock and supplied profiles must match. A protected current
Module bridge still owns freshness/completeness; a transcript alone is historical evidence.
The package cut cannot lose known history or rebind its immutable identity. Service
integration, BP03 and BP04 current predicates are protected synthetic owner inputs, not
untrusted JSON authority. Every source has immutable subject/outcome and monotone current
revision. Admission binds the full configuration/deployment/profile/test-context subject;
new configuration requires new admission. Unknown/missing/stale inputs dominate negatives.

Each request binds actor/lineage, scope, purpose, policy, full payload Digest, idempotency,
an explicit sorted role/source current-input revision set, and exact command plus
configuration/activation predecessors. The set must exactly match the protected bridge
rows; decisions additionally bind the complete input-record references. Decision,
local successor, replay claim and untransported publication intent commit atomically in
memory. Negative decisions do not fabricate successful lifecycle changes. Revocation or
unknown current use withdraws new use while retaining resource/effect obligations. Drain
blocks new work before cleanup. Only a separate authorized stop/reconcile with exact BP04
clear-effects/proven-cleanup and retained-data input can establish inactive cleanup and
release the instance/resource reservation. Unknown cleanup blocks identity reuse; changes
to binding/configuration/purpose cannot retarget a live activation. Heartbeat, Endpoint,
Credential, framework objects, reachability and historic receipts never reactivate.

Positive paths remain synthetic restricted tests with exact fixture/purpose/limits and
cleanup/reconciliation owners. Formal positive paths remain unresolved: the accepted Gate
Contract needed for formal admission is absent. No test/formal authority mixing.

## Alternatives and reuse

Reuse admitted JSON Schema/JCS, actual CT10 Provider/CT09 compound identity checks and CT39
read-only transcript validation. Existing CT33 resource primitives bind invocation/technical/
transformation subjects; CT35 consume binds a delivery slot. Neither result is relabelled
as Provider activation capacity or Lease. Their complete future composition remains separate.
Deployment controllers, SDK sessions and framework registries can supply physical observations
but cannot own Veronica lifecycle/current authorization. The only custom mechanism here is
the finite semantic reference oracle; no new runtime framework/dependency/service is selected.

## Non-goals

No upstream Blueprint/candidate/tool/lock/environment/AGENTS changes, actual Provider process,
secret release, network/invocation, resource allocation, full BP03/BP04 gateway composition,
formal admission/qualification/Gate issuance, public target or protocol selection, Skill
lifecycle (F08.3), complete Contract, Application, durable/distributed transaction or production claim.
No feasibility invocation is rerun.

## Ownership and exact paths

Main owns design/core/schema/catalog/launcher/integration/docs. Scoped implementation_agent
may own tests/fixtures; ownership returns before main edits them. Reviewers are read-only,
inspect exact committed candidates and create no child agents. Whitelist:

- STATUS.md
- plans/README.md
- plans/CT40_PROVIDER_CONFIGURATION_AND_ACTIVATION.md
- plans/contract_foundation/CT40_REVIEW.md
- spec/contract/candidates/provider_lifecycle_v1/README.md
- spec/contract/candidates/provider_lifecycle_v1/ENCODING.md
- spec/contract/candidates/provider_lifecycle_v1/catalog.json
- spec/contract/candidates/provider_lifecycle_v1/run.py
- spec/contract/candidates/provider_lifecycle_v1/validate_provider_lifecycle.py
- spec/contract/candidates/provider_lifecycle_v1/schemas/provider_lifecycle.schema.json
- spec/contract/candidates/provider_lifecycle_v1/tests/test_provider_lifecycle_contract.py
- spec/contract/candidates/provider_lifecycle_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct40-*` only.

## Verification

No-symlink actual paths, whitelist, JSON/AST/local links, `git diff --check`; manual Python
uses -I -S -B with the already admitted Darwin arm64 tool closure. Current and identical-byte
no-Git isolated tests/fixtures plus unchanged CT10 and CT39 relevant regressions. Cases cover
exact identity/profile/deployment, protected references and no secret field, configuration
versus activation versus work conjunction, Module current history, subject rebind/ABA,
admission and mixed purpose, revocation/denial/unknown, drain/in-flight cleanup/fence drift,
no reuse after unknown stop, fresh activation after config change, missing/stale/conflicting
owner inputs, exact replay/commit windows/CAS, corruption/strict numeric and lexical encoding.
Independent security/reliability and semantic findings must close on final combined bytes.
Finite synthetic checks are not live owner authentication, physical proof or production tests.

## Acceptance results

Corrected current and identical-byte no-Git execution each passed **35 tests / 35
scenarios**. Unchanged CT10 regression passed **43 tests** and CT39 passed **44 tests**.
All 397 committed runtime files matched source/export before and after execution.
Physical paths, the 12-path whitelist, JSON/AST, changed local links and diff checks
passed. All commands ended and owned temporary exports/helper were removed.

Final independent security/reliability and semantic reviews each report **0 Blocker /
0 Major / 0 Minor**. The two initial semantic Major findings (request source-revision
binding and original activation configuration on drain/stop) and stale-index Minor are
closed with targeted assertions. Malformed CT39 transcript rejection is normalized;
complete owner history is reconstructed once into a fresh unexposed local model before
reads. No open finding remains. See [review](contract_foundation/CT40_REVIEW.md).

## Stop, rollback, deviations and risks

Stop affected work on input/tool/authority drift, unexpected edits, unprovable currentness,
invalid evidence or open required finding. Update this plan before material scope/input changes.
Preserve reviewable diff; rollback only by explicit new commit, never shared-history rewrite.
No architecture deviation. Owner authentication/current completeness, distributed enforcement,
actual cleanup and persistence remain protected premises. A rejected transaction retains no
new external knowledge; the bridge must reacquire a complete current cut. This finite scope
requires cleanup under the activation fence; recovery after lost fencing remains future BP04
composition. After closure, index F08.3 Skill lifecycle/interoperability separately; later
work and the whole project are not a fixed step count.
