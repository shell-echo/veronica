# CT41 Skill lifecycle and interoperability mapping

## Status and phases

`accepted / skill-lifecycle-interoperability-slice-closed`. Authority/scope, finite
implementation, combined verification, exact-candidate independent reviews and local
delivery are complete. This slice has **0 remaining items**. This is F08.3 only;
full Contract and Application remain unfinished. Locally committed, not pushed.

## Authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Applicable inputs: member09 common decision, Skill lifecycle/interoperability and restricted
test/formal boundaries; ADR-BP02R3-001-R1; member03 Skill identity/classification; member07
current safety, exact modes and Skill predicates; member00 canonical/lineage rules;
member01 ownership/transactions; member04 current access; member08 immutable current heads
and publication. The launcher validates the accepted package. CT13/CT28 and CT09/CT07/CT02
are byte-pinned executable reuse, not additional architecture authority.

## Scope and ownership boundaries

Two independent finite owner streams: Skill Lifecycle Authority and Interoperability Mapping
Authority. Skill installation and activation consume exact CT13 immutable content/classification
through validated CT28 safety history, importer provenance, closed output set, representation,
source cut, interpretation mode and protected current BP03 handling/access/authorization inputs.
Executable content also requires a separately admitted Module/Provider execution boundary;
Skill data is never treated as its importer Module. All positive paths are synthetic restricted
tests with bounded limits; no tool, code, parser, Provider or network is executed.

Install/update/re-import compare exact current installation and activation predecessors.
Activate/deactivate/fresh consumption remain distinct; denied/unresolved cannot fabricate a
successful transition. Share binds an exact recipient scope/actor and current BP03 access,
records a bounded handoff only, and cannot install or authorize a recipient. Revoke blocks new
use and copied-content restoration. Uninstall consumes separate cleanup and retained-data
premises; unknown effects retain the installation obligation. Tenant sharing is not permission.

Each mapping direction is a separate immutable key with exact specification, SDK,
implementation, role, input/output CT09 Port/Profile, representation, loss/order/completion/error
contracts. Mapping consumption is exact and current; names, same SDK, equal payload or success
cannot supply missing maps or reverse direction. No concrete protocol or compatibility is selected.

Each request binds actor/lineage, scope, purpose, policy, operation, full payload Digest,
idempotency, exact current owner-source inputs and predecessor. Atomic local decision/state/
replay/publication intent, immutable source subject/outcome and monotone revisions are required.
Protected bridge premises assert external currentness; transcript replay alone does not.
BP01 Context authority, BP03 access/safety and BP04 effects/cleanup keep their own writers.

## Alternatives and reuse

Reuse the admitted JSON Schema/JCS/lineage validators, actual CT13/CT28 owner replay and CT09
compound identities. Package managers, Skill import formats and protocol SDKs may produce
observations, but cannot own accepted lifecycle/current-access semantics. CT39/CT40 provide
the established protected execution-boundary pattern; their live execution composition is not
reimplemented here. The custom part is a bounded semantic oracle over these exact inputs.
No new dependency, SDK, framework, wire protocol or runtime service is selected.

## Non-goals

No Blueprint/upstream candidate/tool/lock/environment/AGENTS changes, feasibility rerun, real
installation/execution, Credential release, cross-owner write, full BP03/BP04 gateway integration,
formal admission/qualification/Gate/public target, MCP/Agent Skills wire promise, durable storage,
complete Contract, Application or production claim. No implicit restoration after revocation.

## Ownership and whitelist

Main owns architecture/core/schema/catalog/launcher/docs and integration. A scoped
implementation_agent may own the tests/fixtures after the API is fixed; read-only independent
reviewers inspect exact candidate commits. Agents do not create child agents.

- STATUS.md
- plans/README.md
- plans/CT41_SKILL_LIFECYCLE_AND_INTEROPERABILITY.md
- plans/contract_foundation/CT41_REVIEW.md
- spec/contract/candidates/skill_lifecycle_v1/README.md
- spec/contract/candidates/skill_lifecycle_v1/ENCODING.md
- spec/contract/candidates/skill_lifecycle_v1/catalog.json
- spec/contract/candidates/skill_lifecycle_v1/run.py
- spec/contract/candidates/skill_lifecycle_v1/validate_skill_lifecycle.py
- spec/contract/candidates/skill_lifecycle_v1/schemas/skill_lifecycle.schema.json
- spec/contract/candidates/skill_lifecycle_v1/tests/test_skill_lifecycle_contract.py
- spec/contract/candidates/skill_lifecycle_v1/fixtures/cases.json

Owned temporary files: `plans/contract_foundation/.checks/ct41-*` only.

## Verification

Actual nonsymlink paths, whitelist, JSON/AST/local-link checks and `git diff --check`;
manual Python uses -I -S -B and the existing admitted Darwin arm64 closure. Current and
identical-byte no-Git isolated tests/fixtures plus unchanged CT13/CT28/CT09 relevant regressions.
Tests cover exact package/closure and safety history, declarative non-grant, executable boundary,
current access/mode/source cuts, private/shared scope, revocation/copy/update/re-import/uninstall,
cleanup unknown and immutable observation-content binding, stale predecessors, atomic failure/replay/CAS, source ABA/rebind, current proof
rollback, strict numeric/lexical encoding and one-direction mapping with every semantic field.
Security/reliability and semantic independent reviews must close on the combined candidate.

The final current and identical-byte no-Git candidate each passed **35 tests and 35
fixture scenarios**. Unchanged CT13 **48**, CT28 **33** and CT09 **63** regression tests
passed. All 405 exported runtime/input files matched the source before and after execution.
Path, whitelist, JSON/AST, local-link and diff checks passed. Final independent security/
reliability and semantic reviews each reported **0 Blocker / 0 Major / 0 Minor**;
the cleanup-observation rebinding Major and stale-index Minor are closed. All validation
commands ended and owned temporary files were removed. See [review](contract_foundation/CT41_REVIEW.md).

## Stop conditions and rollback

Stop affected work on upstream/lock/accepted-input drift, authority gaps, shared-writer conflict,
unverifiable state or unresolved necessary review. Preserve the diff and report the exact cause.
Scope/input/validation changes require updating this plan first. Rollback uses a new explicit
commit or indexed slice; no reset, history rewrite or removal of unrelated work.

## Deviations and remaining risks

No authority or scope deviation. Current source acquisition/authenticity and physical enforcement remain
protected synthetic premises. Safety and classification proof is actual finite oracle replay,
not an independent real runtime or production test. Formal positives and protocol compatibility
remain unavailable; complete Contract composition and Application require later slices.

Next is F08.4 Offering and deterministic selection, requiring a separately indexed plan
against accepted r27 member09 and ADR-BP02R3-002-R1. This plan does not authorize that slice.
