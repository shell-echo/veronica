# CT27 Interpretation safety

## Status and phases

`accepted / interpretation-safety-slice-closed`. This independent slice implements F06.2 only.
The clean execution baseline is locked in task context. Local implementation,
validation, independent review and commits are authorized; push is not authorized.

1. Lock authority, compare reuse alternatives and index this plan (complete).
2. Implement the bounded interpretation owner and directed adapter (complete).
3. Validate current/no-Git snapshots, independently review, resolve findings and close (complete).

All three phases are complete; this slice has zero remaining items. Next is F06.3
Skill safety, requiring a separately indexed plan locked to accepted r27 member07
and ADR-BP03R3-003-R1 before implementation.

## Authority and ownership

Sole architecture input is accepted `veronica-blueprint-kernel-v1-revision-0027`,
Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member07 scope/common revision discipline, Interpretation modes, directed
consumption, ownership and F2/F3/F6/F7/F8; ADR-BP03R3-002-R1. Reuse member00 identity/
lineage, member01 ownership, member02 exact Context, member06 data ownership and
member08 immutable-current discipline through the unchanged pinned CT26 source inputs.
CT26, CT22, CT15 and their dependencies are executable inputs, not architecture.

Interpretation Safety Authority alone issues allowed/denied/unresolved revisions.
Content Safety, Skill Safety and Artifact Scan remain separate owners. BP01 owns
roles, source cuts and Context consumption; BP02 owns outputs and completion;
BP03R2 owns data predicates/handling; BP03 owns authorization; BP04 owns enforcement,
attempts and real dispatch. A parser, scanner, MIME claim or sandbox supplies no grant.

## Scope, alternatives and finite profile

Reuse the admitted JSON Schema/JCS stack for closed encoding and exact references,
and actual CT26/CT22/CT15 for upstream content safety and a directed source-read chain.
Generic parsers/media frameworks, policy engines and sandboxes can supply observations
or enforce limits but do not implement these owner-specific immutable facts and
current-head/authorization bindings. Only the missing finite owner/adapter is custom;
no parser, policy engine, package or service is selected or introduced.

The bounded same-Principal profile binds one exact source data subject/cut, a finite
rooted archive/embedded/referenced closure, claimed and observed representation/media,
one governed mode identity, consumer, purpose, destination, trust boundary, processor,
profile, requested resource limits, active behavior and network/file/process/Credential/
data scopes. Mode recognition comes from exact current protected policy, not a closed
schema enum; the eight named modes and explicitly governed extensions are distinct.
Opaque storage/pass-through never implies interpretation or execution.

An interpretation intent has no downstream decision/operation/context references.
Its deterministic protected content-consumer projection is included in CT26's actual
content payload, and therefore in CT15's operation Digest and CT22's exact binding.
CT27 verifies that projection itself. Changing intent requires a new source operation/
CT26 context identity; policy/evidence drift for the same intent uses immutable CAS
successors. Unknown or mismatched ownership cannot reserve a current decision head.

Policy binds exact processor/profile, recognized modes/formats/traits, resource and
scope ceilings, inspection evidence, canonical coverage and an acyclic prerequisite
graph. Actual CT26 current safety is required; Skill/scan prerequisites are explicitly
protected normalized inputs, not complete implementations of those future owners.
The graph cannot consume itself, a decision being produced, or downstream handling,
authorization, attempts, completion, eligibility or delivery. Incomplete/unreachable
regions and unbounded resources supply no positive predicate. Inspection and usage
observations are synthetic protected premises, not real detection or enforcement.

Predicate-only consumption binds the exact mode and intent and grants no action.
Only the existing model_consume technical read profile may use the guarded adapter;
it checks the actual BP01 target mode, revalidates interpretation and CT26 before each
CT26 -> CT22 -> CT15 handling/authorization/fresh-consume step, and rejects inner cache
reuse. Other modes are finite predicates only; a read grant cannot masquerade as
parse/render/transform/execute dispatch. All external grant flags remain false.

## Non-goals

No real parsing, decoding, rendering, model call, transform, execute, network, install,
resource enforcement, detector efficacy, durable transaction, full F01/Skill/scan/data
owner composition, cross-Principal profile, dependency/tool/Blueprint changes,
feasibility reruns, complete Contract, Application, platform Gate or production claim.

## Paths and owners

Main owns requirements, core/schema/launcher/catalog/docs/integration and acceptance.
A delegated writer may own only tests/fixtures after an explicit interface handoff.
Independent reviewers are read-only; no recursive agents. Manual Python uses -I -S -B.

- STATUS.md
- plans/README.md
- plans/CT27_INTERPRETATION_SAFETY.md
- plans/contract_foundation/CT27_REVIEW.md
- spec/contract/candidates/interpretation_safety_v1/README.md
- spec/contract/candidates/interpretation_safety_v1/ENCODING.md
- spec/contract/candidates/interpretation_safety_v1/catalog.json
- spec/contract/candidates/interpretation_safety_v1/run.py
- spec/contract/candidates/interpretation_safety_v1/validate_interpretation_safety.py
- spec/contract/candidates/interpretation_safety_v1/schemas/interpretation_safety.schema.json
- spec/contract/candidates/interpretation_safety_v1/tests/test_interpretation_safety_contract.py
- spec/contract/candidates/interpretation_safety_v1/fixtures/cases.json

Owned temporary exports only: plans/contract_foundation/.checks/ct27-*.
All other tracked files remain unchanged.

## Validation, stopping and rollback

Exercise all named modes, governed/unknown mode identities, opaque non-elevation,
representation/closure drift, polyglot/active/encrypted/partial/unreachable regions,
resource/scope ceilings, missing prerequisites, cycles and governance self-dependency.
Test source/intent/ownership binding, CAS, idempotency, damaged heads, expiry, negative
successors, detached history, actual directed chain and complete failure atomicity.
Run current/no-Git fixtures/tests, unchanged CT26 regression, path/source-pin/link
checks and git diff --check. Non-implementing security/reliability and semantic reviews
inspect an exact committed candidate after writers stop; final evidence must match it.

Authority/input drift, unclosed findings, unsafe effects, scope or validation changes
stop affected writes; update the plan first and retain reviewable changes. Committed
repairs use explicit new commits, never reset or rewritten shared history.

## Deviations and remaining risks

No architecture, dependency or scope deviation. Current and no-Git execution each
passed 29 tests and 29 scenarios; unchanged CT26 passed 27 regression tests.
All 293 source/export files matched before and after execution. Path, local link,
schema/source and diff checks passed; temporary exports were removed and all related
processes exited. Security/reliability and semantic final independent reviews each
reported 0 Blocker / 0 Major / 0 Minor; no finding remains open.
Protected intent projection,
mode governance, observations and complete current inputs are finite trust premises;
failed observations do not supply durable freshness. No broader maturity is inferred.


## Review corrections

Both distinct Major findings are closed. Every fresh data delegation rejects
historical CT26/CT22 results and applicable CT15 authorization results. Structural
prerequisite set and graph checks run before domain-gap issuance; missing leaves
cannot hide known forbidden branches. Regressions first reproduced both failures,
then passed with the fixes, covering same-database successors at all three cache
boundaries and negative upstream combined with invalid initial/successor graphs.
The final current/no-Git results and independent re-reviews cover these corrections.
