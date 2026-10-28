# CT46 Witness scenario and applicability

## Status and phases

`accepted / scenario-applicability-slice-closed`. F09.1 only; this slice has no
remaining implementation, validation, review or local closeout items. Current and
no-Git each passed 32 tests and 32 fixture cases; unchanged CT02 33 and CT07 78
regressions passed. The 441-file export remained identical. Independent semantic
and security/reliability final reviews both closed at 0 Blocker / 0 Major / 0 Minor.
Local commits only; no push. Full Contract and Application remain unfinished.

## Authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member10 authority, scenario/applicability/coverage, independence and execution
boundaries and negatives; ADR-BP05-001-R1; member01 WitnessScenarioRevision high-level
inputs/outputs and sole-writer transactions; member00 identity/lineage/applicability;
member09 explicit zero target declaration; member11 assessment environment/evidence
ownership; member08 immutable current heads. CT02 lineage and CT07 record primitives
are pinned executable reuse, not an alternative architecture authority.

## Scope and ownership

Witness Scenario Authority and Witness Applicability Authority have separate journals.
The bounded Kernel-witness design profile preserves all eleven member10 source coverage
rows and all four Tenant-shared/Principal-private MCP/Skill governance cases. These are
exact revision-local obligation references and source-owner declarations, not a permanent
scenario/type enumeration or protocol support. Scenario/fixture/branch identities are
distinct; execution identities and records are reserved for F09.2.

An immutable scenario binds exact Blueprint/ADR and this unissued Contract input,
purpose/subject class, fixture/source revisions, two distinct product lineages, high-level
intent/grant/source/eligibility/security/resource inputs, deterministic setup/order/seeds,
positive/adversarial/fault branch design, exact expected owner outcomes and observation
interfaces, evaluator, limits, cleanup/rollback/stops and validity. Branch references and
owner declarations bind the whole source coverage requirement; structural design checks
do not prove the semantic adequacy of an opaque evaluator or a successful execution.
Current design/authorization/environment/handling assertions remain protected premises.

Applicability replays the exact independent scenario journal and fresh consumption receipt.
For an exact protected Kernel subject, environment and current accepted target declaration,
it computes a total ordered map of fifteen mandatory entries. Missing bindings, unknown
subject/source/currentness or stale scenario yield unresolved entries. Rule references are
derived from the accepted obligations; callers cannot select classifications or invent
positive exclusions. The vocabulary remains required/not-applicable/unresolved, but none
of this profile's fifteen mandatory entries has an accepted exclusion. Zero public targets
produce zero per-target child rows, not an invented placeholder classified not-applicable.
The eleventh source coverage row still requires checking that exact declaration.

Scope cases use explicit normalized synthetic integration references and actual CT02
lineage validation, including same-Tenant peers and another BusinessApplication. This
defines coverage design only; no sharing, discovery, installation, execution or wire
protocol compatibility is authorized. Scenario/current applicability never grants Witness
success, Gate, Kernel portability, qualification, freeze, deployment or production.

## Alternatives and reuse

Reuse admitted JSON Schema/JCS, pinned CT02 lineage and CT07 immutable records plus the
reviewed isolated launcher. The standard-library unittest/pytest runner approach, JSON Schema alone and protocol SDKs
cannot own accepted obligation applicability or separate source authority from observations.
Custom code is limited to the finite domain oracle and exact source projection; it does
not implement a test engine, scheduler, signature verifier or new external dependency.

## Non-goals

No Blueprint, AGENTS, upstream candidates, tools/lock/environment changes; no feasibility
reruns, real Witness execution, implementation independence/counting, execution verdicts
(F09.2), product Evaluation (F09.3), typed Gate/environment/evidence issuance (F10), new public
targets, protocol support, live authorization or distributed durability. No full Contract,
Application, Gate/freeze/production claim, network, credentials or external side effects.

## Ownership and whitelist

Main owns architecture, schema/core, adapters and integration. A scoped implementation_agent
may own tests/fixtures after API handoff. Independent reviewers remain read-only. One writer
per file; no child delegation. Same role configuration and acknowledged metadata limits apply.

- STATUS.md
- plans/README.md
- plans/CT46_WITNESS_SCENARIO_AND_APPLICABILITY.md
- plans/contract_foundation/CT46_REVIEW.md
- spec/contract/candidates/witness_applicability_v1/README.md
- spec/contract/candidates/witness_applicability_v1/ENCODING.md
- spec/contract/candidates/witness_applicability_v1/catalog.json
- spec/contract/candidates/witness_applicability_v1/run.py
- spec/contract/candidates/witness_applicability_v1/validate_witness_applicability.py
- spec/contract/candidates/witness_applicability_v1/schemas/witness_applicability.schema.json
- spec/contract/candidates/witness_applicability_v1/tests/test_witness_applicability_contract.py
- spec/contract/candidates/witness_applicability_v1/fixtures/cases.json

Temporary assets: only `plans/contract_foundation/.checks/ct46-*`.

## Verification

Check actual nonsymlink paths, exact whitelist, JSON/AST/local links and git diff --check.
Manual Python uses -I -S -B and the existing admitted Darwin arm64 tools. Current and
identical-byte no-Git tests/fixtures plus unchanged CT02/CT07 regressions are required.
Cover all 11+4 obligations, zero-target child rows versus missing target input, omission/
duplicate/order/owner conflicts, unknown/forged exclusion rules, scenario/fixture identity,
explicit deterministic branches and observations, cross-lineage and private/shared cases,
two separate writers, actual scenario replay/receipt, revocation/expiry/input invalidation,
CAS/idempotency/crash/detached state and bounded closed schemas. Final independent security/
reliability and semantic reviews must close on the same combined candidate. No tests are
counted as real independent implementations or Witness/Gate results.

## Stop conditions and rollback

Stop affected work on authority/input/lock drift, platform admission failure, conflicting
writers, invalid evidence, unresolved required findings or unverifiable current state.
Update the plan before material scope/input/verification changes. Preserve reviewable diff.
Rollback uses a new explicit commit or separately indexed slice, never reset/history rewrite.

## Delivery and review

The shared Major finding from independent review is closed: rejected or unknown
requests cannot reserve an unpublished Scenario revision or advance input currentness.
Audit records retain rejected bytes without asserting foreign facts; replay imports
only verified bindings. New recovery assertions preserve old rejection history and
immutable published facts. Strict Digest/Revision encoding rejects trailing newlines.
No implementation owner was treated as an independent reviewer. See the
[review record](contract_foundation/CT46_REVIEW.md) for final verification boundaries.

## Deviations and remaining risks

No authority deviation. Protected design, source-owner truth, authenticated currentness,
observation permission and complete external cuts are premises. The finite Kernel profile
does not encode arbitrary future subject classes or Profile-specific exclusions. Full F10
typed subjects/environment/evidence and live BP03/BP04 composition remain pending; later
execution must independently satisfy admission/authorization and preserve real failures.
Next is separately planned F09.2 Independence and execution, not implemented here.
