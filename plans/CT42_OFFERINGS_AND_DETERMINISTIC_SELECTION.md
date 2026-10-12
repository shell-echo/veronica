# CT42 Offerings and deterministic selection

## Status and phases

`in_progress / implementation`. F08.4 only: authority/scope locked; implementation,
current/no-Git validation, necessary independent review and local closeout remain.
Full Contract and Application remain unfinished. Local commits authorized; no push.

## Authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member09 common governed decision, Offerings/selection and test/formal boundaries;
ADR-BP02R3-002-R1; member03 exact Port/Profile, scope/checkpoints and Provider binding;
member02 Context Engineering; member00 canonical/lineage; member01 logical owners;
member04 operation authorization ownership; member08 immutable heads and dispatch
reconciliation. Actual pinned CT40/CT10/CT09/CT02 reuse is executable evidence, not
additional architecture authority. The launcher verifies the accepted package tuple.

## Scope and ownership

Separate Offering and Selection Authority streams over exact authenticated Principal
scope. Immutable Capability/Model offerings bind exact Provider binding/configuration,
Port/Profile and scope; model-specific input/output representation, role compatibility,
capacity, completion, usage dimensions and protected model-revision observation remain
separate from tool operation semantics and effect/reconciliation capabilities.

Versioned selection policies encode explicit finite eligibility filters, ordered preference,
cost/latency constraints, deterministic tie-break and fallback conditions. Selection binds
the exact declared candidate universe and derived eligible sequence, requirement/Profile,
representation/source cut, current lifecycle revisions, policy, chosen offering/binding,
reason and predecessor. Complete empty eligibility yields no-match; missing/stale/conflicting
inputs yield unresolved, never an implicit empty set or a backend-chosen extra candidate.

Read-only replay consumes actual Offering and CT40 Provider histories, with exact current
protected bridge inputs still required. Reselection preserves semantic operation identity,
requires fresh BP03 authorization and BP01 Context evaluation, and retains the last selected
effect boundary across negative intermediate decisions. Possible prior dispatch requires
BP04 reconciliation before another target; known-not-dispatched does not waive reauthorization.
The protected BP04 observation carries its exact prior observation and, for a reconciled
state, an explicit reconciliation reference. Per-selection current observation and pending
effect knowledge cannot roll back; an older observation cannot erase later uncertainty.
Selection never constructs Context, truncates sources, issues usage or dispatches work.
Atomic bounded local decisions/CAS/replay/publication intent retain independent owners.

## Alternatives and reuse

Reuse the admitted JSON Schema/JCS and authenticated lineage, exact CT09/CT10 identities,
and pinned CT40 finite current-use oracle. Provider routing SDKs, package registries and
model-name routers cannot issue Veronica-owned exact selection/authorization/Context or
reconciliation facts; no concrete backend or protocol is selected. The custom part is a
bounded deterministic semantic oracle and narrow read-only adapters. There is no new
package, service, SDK, installation, dependency lock or transport implementation.

## Non-goals

No Blueprint/upstream candidate/tool/environment/AGENTS edits, feasibility reruns, live
Provider/credential/network/code execution, public compatibility, formal admission or Gate,
F08.5 completion, complete BP01/BP03/BP04 composition, durable concurrent storage, full
Contract/Application or deployment/production claim. Positive paths are synthetic restricted
tests; formal positive eligibility remains unresolved. Numeric units and ordered policy
encoding are finite Contract choices, not a universal model/modality or routing policy.

## Ownership and whitelist

Main owns architecture, core, schema, launcher, catalog, candidate docs and integration.
A scoped implementation_agent may own tests/fixtures once the API is fixed. Independent
reviewers are read-only on exact candidate commits. No child delegation.

- STATUS.md
- plans/README.md
- plans/CT42_OFFERINGS_AND_DETERMINISTIC_SELECTION.md
- plans/contract_foundation/CT42_REVIEW.md
- spec/contract/candidates/offering_selection_v1/README.md
- spec/contract/candidates/offering_selection_v1/ENCODING.md
- spec/contract/candidates/offering_selection_v1/catalog.json
- spec/contract/candidates/offering_selection_v1/run.py
- spec/contract/candidates/offering_selection_v1/validate_offering_selection.py
- spec/contract/candidates/offering_selection_v1/schemas/offering_selection.schema.json
- spec/contract/candidates/offering_selection_v1/tests/test_offering_selection_contract.py
- spec/contract/candidates/offering_selection_v1/fixtures/cases.json

Owned temporary files: `plans/contract_foundation/.checks/ct42-*` only.

## Verification

Check actual nonsymlink paths, exact whitelist, JSON/AST/local links and git diff --check.
Manual Python uses -I -S -B; existing admitted Darwin arm64 closure only. Verify current
and byte-identical no-Git tests/fixtures, relevant unchanged CT40/CT09 regressions, strict
schema/ref/numeric encoding and accepted source tuple. Cover exact offering identities,
model/tool fields, scope contraction, immutable observations, complete versus unknown
candidate sets, deterministic filters/order/ties, no undeclared winner, current lifecycle,
new authorization/Context on reselection, possible effects/reconciliation, negative
intermediate decisions, old-observation replay after possible dispatch, explicit new
reconciliation successors, atomic failure/CAS/replay, source revision/subject rollback and
non-grants. Independent security/reliability and semantic reviews must close on the final
combined candidate; evidence after relevant changes is revalidated.

## Stop conditions and rollback

Stop affected work on missing authority, scope/input/lock drift, shared-writer conflict,
unverifiable state or unresolved necessary review. Update this plan before material scope,
input or validation changes. Preserve reviewable diff. Rollback uses a new explicit commit
or indexed slice, never reset or shared-history rewrite; preserve unrelated user work.

## Deviations and remaining risks

None recorded. Protected source authenticity, completeness and currentness are explicit
synthetic premises; transcript replay alone is not live freshness. BP01 Context and BP04
reconciliation remain owner-issued inputs, not facts this selection owner may fabricate.
Physical execution, cross-instance uniqueness and persistence, complete owner composition,
formal admission, full Contract and Application require later slices.
