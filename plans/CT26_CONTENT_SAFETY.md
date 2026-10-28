# CT26 Content safety

## Status and phases

`accepted / content-safety-slice-closed`. This slice implements F06.1 only. Local implementation,
validation, independent review and commits are authorized; pushing remains deferred.
Execution baseline is locked in task context, not used as architecture authority.

1. Lock authority and finite profile, index this plan (complete).
2. Implement immutable content-safety decisions and directed consumption (complete).
3. Validate current/no-Git snapshots, independent reviews, resolve findings and close locally (complete).

All phases are complete; **this slice has 0 remaining items**. Results and closed
findings are recorded in [the review](contract_foundation/CT26_REVIEW.md).

## Authority and ownership

Sole architecture is accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Read member07 common revision discipline, Content safety, directed consumption,
ownership and F1/F7/F8; ADR-BP03R3-001-R1; member02 Context/Context Engineering;
member00 identity/lineage; member01 fact ownership; member06 authority and classification/
handling; member08 immutable publication. Pinned CT07, CT22 and CT15 are executable
inputs, not new architecture. Their upstream byte-pinned dependencies remain unchanged.

Content Safety Authority alone issues satisfied/denied/unresolved decisions. BP01 owns
source cuts, declared roles and precedence; content cannot supply or change them.
BP03R2 owns classification, privacy, lifecycle, export and handling. BP03 owns final
authorization. BP04 owns physical dispatch and reliability. None is inferred from a
fixture result, scanner observation, model claim, quoted policy or equal bytes.

## Scope and alternatives

Reuse admitted JSON Schema/JCS, CT07 source/cut/context structural validators and real
CT22 classification/handling plus CT15 authorization/consume. Parser or DLP libraries,
policy engines and model guardrails may inspect content but do not supply Veronica
immutable owner identity, exact current predicates or cross-owner authorization.
Only encode that missing finite domain oracle and adapter; no new dependency or
implementation selection is made. Inspection evidence remains a protected synthetic
input, not proof of a real detector's effectiveness.

The finite same-Principal profile governs one technical read operation over an exact
BP01 Context and complete source cut. A protected mapping binds CT07 source records,
roles, provenance, representation and unit bytes to exact CT22 data subjects. CT07's
actual structural checks run without issuing a BP01 consumption result; complete F01
consumption and CT08 history/memory composition remain separate integration work.
Role vocabulary remains BP01 policy input. Nested/quoted/encoded/model-generated
instructions remain unit content, with no interpretation or execution permission.

An immutable protected current safety policy binds exact context, rules, evidence
issuers, complete evidence and coverage, allowed source kinds/roles and effect.
Decisions bind current policy, exact classifications and their outputs, three
normalized upstream privacy/lifecycle/export predicates, canonical unique evidence/
coverage, uncertainty/omissions, reason, expiry, issuance and expected-current head.
Upstream inputs never include downstream handling, final authorization, attempt or
execution. Unknown/incomplete/mismatched input supplies no positive predicate.

One logical operation/context has one decision key across revisions. Before issuance,
the current protected context and requested operation must prove the request's exact
scope/actor ownership outside domain-gap conversion; unknown or mismatched ownership
cannot reserve a head. A revoked current context or revoked/unknown current operation
can yield unresolved for its proven owner; positive safety requires active context
and proposed operation. Expected absence
or exact predecessor CAS, same-payload historical replay, negative successors,
current-source/policy drift and known rollback prevention are explicit. Damaged heads
stop consumption and issuance without automatic repair. All transitions stage owner,
adapter, knowledge, event and publication state atomically in the serial fixture.
Complete current protected inputs must persist across failures; failed attempts do
not durably learn newly supplied source state.

A predicate-only consume rechecks current safety and grants no action. The guarded
data adapter requires the same positive safety decision for handling, authorization
and fresh consume, runs actual CT22/CT15 validators, rejects historical nested consume
reuse, and records only a fixture execution reference. Scope, subject, action, purpose,
source cut, representation, consumer and complete content payload remain exact.

## Non-goals

No real detector, parser, interpretation, scanner, Skill safety, content execution,
network call, install, BP01 intent/role writer, durable transaction, full CT08/CT23/
CT24/CT25 composition, cross-Principal profile, Blueprint/tool changes, feasibility
rerun, full Contract, Application, platform Gate, deployment or production claim.

## Paths and owners

Main owns core/schema/launcher/catalog/docs/integration. A delegated test writer may
own only tests and fixtures after interface handoff. Independent reviewers are read-only;
no recursive delegation. Manual Python uses `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT26_CONTENT_SAFETY.md
- plans/contract_foundation/CT26_REVIEW.md
- spec/contract/candidates/content_safety_v1/README.md
- spec/contract/candidates/content_safety_v1/ENCODING.md
- spec/contract/candidates/content_safety_v1/catalog.json
- spec/contract/candidates/content_safety_v1/run.py
- spec/contract/candidates/content_safety_v1/validate_content_safety.py
- spec/contract/candidates/content_safety_v1/schemas/content_safety.schema.json
- spec/contract/candidates/content_safety_v1/tests/test_content_safety_contract.py
- spec/contract/candidates/content_safety_v1/fixtures/cases.json

Only owned temporary exports `plans/contract_foundation/.checks/ct26-*` may be created
and removed. All other tracked bytes stay unchanged.

## Validation, stopping and rollback

Exercise nested/quoted/encoded/retrieved/model/claimed-system content, exact role and
precedence, same-Tenant cross-Principal rejection, provenance/representation/coverage,
unknown/incomplete/conflicting evidence, expiry/revocation/drift, negative successor,
current-head corruption, CAS races, idempotency conflicts, detached recovery and
no-elevation flags. Exercise actual CT22/CT15 chain, exact binding, nested cache reuse,
malformed schemas, bounds and failure atomicity. Run current/no-Git tests and fixtures,
unchanged CT22 regression, path/source-pin/link checks and git diff --check.
Non-implementing security/reliability and semantic reviewers inspect an exact committed
candidate after writers stop; evidence follows final executable bytes.

Authority gaps, scope/input drift, open findings, unsafe effects or invalid evidence
stop affected work; update plan before changed scope and retain reviewable diff.
Committed repairs use a new explicit commit, never reset or shared-history rewriting.

## Deviations and remaining risks

Current/no-Git validation each passed 27 tests and 27 mapped scenarios; unchanged
CT22 passed 32 tests. Both final independent reviews are 0 blocker / 0 major / 0 minor.
The noncanonical-sequence and unproven head-ownership Majors are closed, with complete
state-atomicity and legal-owner recovery regressions. The initial damaged-head
assertion failure was corrected without weakening its rejection or state guarantees.
All 285 source/export files matched their recorded hashes; temporary exports were
removed and all related test/review processes exited. No scope deviation, added
dependency or open finding remains.

Protected role/source mappings, policy and inspection evidence authenticity, complete
current source assertions and normalized privacy/lifecycle/export decisions remain
finite trust premises. They do not establish real threat detection, durable freshness,
full owner composition or production safety. Full Contract and Application remain open.
The next independent slice is F06.2 Interpretation safety, locked to accepted r27
member07 and ADR-BP03R3-002-R1 after its plan is indexed.
