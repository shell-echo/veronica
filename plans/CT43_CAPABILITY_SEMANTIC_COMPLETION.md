# CT43 Capability semantic completion

## Status and phases

`accepted / capability-completion-slice-closed`. F08.5 only, with **0 remaining slice
items**. Finite implementation, current/no-Git validation and necessary independent
review are complete; delivery is locally committed and not pushed. Full Contract and
Application remain unfinished.

## Authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Applicable inputs: member09 scope/common governed decisions and Generic capability
semantic completion; ADR-BP02R3-002-R1; member03 exact Port/Profile/scope, Artifact
eligibility and Transformation completion; member00 canonical identity/lineage;
member01 writer/transaction boundaries; member02 execution/terminal separation;
member04 authorization/contraction; member05 accounting/settlement separation;
member08 immutable heads and dispatch/effect reconciliation. Actual pinned CT12,
CT11, CT10/CT09 and CT02 reuse provides finite executable validation, not new authority.

## Scope and ownership

Capability Operation Authority owns immutable operation revisions and completion
decisions, exact expected-current comparison, replay and atomic publication intent.
An operation binds exact Profile/scope, semantic action, immutable input/source cuts,
ordered required/optional outputs or explicit no-output, completion/loss/order obligations,
and separate invocation, authorization and accounting references. These references do not
merge the owners or assert terminal execution or accounting closure.
This finite content profile requires validated nonempty source inputs when output targets
are requested, so actual CT11 source lineage can be checked without inventing a new
lineage authority. Zero-source generated content is outside this slice; explicit no-output
operations permit an empty source cut, and output targets may all be optional.

Completion is completed/failed/cancelled/unresolved. Completed requires the exact requested
semantics, validated required output revisions, independent Artifact eligibility where
required, current predicates and no unresolved relevant effect. Partial content stays
partial. Failure requires conclusive semantic failure; cancellation requires current
authorized cancellation and converged required effects. Missing callback, timeout, bytes,
transport success and telemetry cannot independently issue semantic completion. Conflicting
final observations are retained and remain unresolved, never latest-arrival wins.

Transformation requests consume the exact existing CT12 operation/completion decision;
CT43 does not reissue or override Transformation semantics. Output content/lineage and
eligibility use the existing CT11 model where applicable. Protected finite projections
bind current BP01 invocation, BP03 predicates/cancellation and BP04 normalized outcome
and effect knowledge. Current consumption revalidates its input cut; historical replay
does not create new permission. Missing/stale/conflicting inputs fail closed.

## Alternatives and reuse

Reuse the admitted JSON Schema/JCS, exact identity/lineage, actual Artifact and
Transformation models and the reviewed isolated launcher. Generic workflow completion
flags, Provider callbacks and transport adapters do not own Veronica semantic decisions,
Artifact eligibility or accounting closure. No runtime framework or protocol is selected.
The custom component is a bounded finite semantic oracle with read-only owner adapters;
no new package, SDK, service, dependency, lock or environment change is needed.

## Non-goals

No Blueprint/upstream candidate/tool/environment/AGENTS modifications, feasibility reruns,
live Provider/credential/network/code execution, concrete framework/protocol selection,
full BP01/BP03/BP04 integration, durable distributed storage or concurrency, formal admission,
full Contract/Application, Gate, public compatibility or deployment/production claims.
F08.6 and later slices are not implemented here. Synthetic owner predicates do not prove
external authenticity, completeness, freshness or arbitrary output quality.

## Ownership and whitelist

Main owns architecture, schema/core, adapter decisions and final integration. A scoped
implementation_agent may own tests/fixtures after the API is fixed. Independent reviewers
are read-only on exact candidate commits. Each file has one writer; no child delegation.

- STATUS.md
- plans/README.md
- plans/CT43_CAPABILITY_SEMANTIC_COMPLETION.md
- plans/contract_foundation/CT43_REVIEW.md
- spec/contract/candidates/capability_completion_v1/README.md
- spec/contract/candidates/capability_completion_v1/ENCODING.md
- spec/contract/candidates/capability_completion_v1/catalog.json
- spec/contract/candidates/capability_completion_v1/run.py
- spec/contract/candidates/capability_completion_v1/validate_capability_completion.py
- spec/contract/candidates/capability_completion_v1/schemas/capability_completion.schema.json
- spec/contract/candidates/capability_completion_v1/tests/test_capability_completion_contract.py
- spec/contract/candidates/capability_completion_v1/fixtures/cases.json

Owned temporary files: `plans/contract_foundation/.checks/ct43-*` only.

## Verification

Check actual nonsymlink paths, exact whitelist, JSON/AST/local links and git diff --check.
Use manual Python -I -S -B and the existing admitted Darwin arm64 closure. Validate current
and byte-identical no-Git fixtures/tests and relevant unchanged CT12/CT11 regressions.
Cover exact operation/Profile/lineage, expected outputs/no-output, omission/order/loss,
partial retention, independent eligibility and revocation, conclusive failure, authorized
cancellation and unknown effects, timeout/callback non-authority, conflicting late finals,
exact Transformation decision/reference-only behavior, stale current cuts, CAS/replay,
atomic failure, detached state, source/observation rollback or rebind and non-grants.
Independent security/reliability and semantic review must close on the final combination.
Revalidate evidence after related code/input changes; do not add subtask passes as proof
of the complete combination.

Current and identical-byte no-Git isolated validation each passed **31 tests and 31
fixture scenarios**. Unchanged CT12 **42** and CT11 **37** regression tests passed.
All **421** exported runtime/input files matched before and after execution. The twelve
paths, JSON/AST, local links and git diff --check passed. Independent security/reliability
and semantic reviews both closed at **0 Blocker / 0 Major / 0 Minor**. The optional-only
target rejection Major and finite-coverage disclosure Minor are fixed and closed.
All commands ended and owned temporary exports/helpers were removed. See the
[review record](contract_foundation/CT43_REVIEW.md) for evidence and limits.

## Stop conditions and rollback

Stop affected work on missing authority, scope/input/lock drift, shared-writer conflict,
unverifiable state or unresolved necessary review. Update this plan before material scope,
input or validation changes. Preserve reviewable diff. Rollback uses a new explicit commit
or indexed slice, never reset/history rewrite; preserve unrelated user work.

## Deviations and remaining risks

No authority deviation. Zero-source generated output is outside the finite coverage;
its independent source-lineage input requires later owner composition. Protected owner
authenticity/currentness/completeness remain synthetic
premises. Semantic content quality is an owner predicate, not a language/model evaluator.
Actual CT11/CT12 replay does not authenticate a live owner or prove current external state.
Rejected transactions do not persist newly supplied upstream knowledge; the protected
source owner must keep later cuts complete and current across failed attempts.
Full owner composition, physical effects/delivery, durable concurrent storage, formal
admission, full Contract and Application remain later work.

## Next slice

F08.6 Restricted tests and qualification requires a separately indexed plan locking
accepted r27 member09 `Restricted test admission, qualification and formal governance`
and ADR-BP02R3-003-R1, with the exact applicable BP03/BP05 prerequisites. Test admission
and qualification remain distinct owners and do not grant formal admission or activate
public ports. F08.6 is not implemented by this slice.
