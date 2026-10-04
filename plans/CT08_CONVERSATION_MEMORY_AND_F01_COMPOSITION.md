# CT08 Conversation, Memory and F01 composition

## Status and authorization

`accepted / conversation-memory-composition-slice-closed`. All three phases are
complete; this slice has zero remaining actions. Owner authorization covers implementation,
verification, independent review/correction and local commits. No push, PR,
installation, acquisition, network, runtime service or experiment. The execution
baseline is locked in task context. CT06/CT07 and accepted architecture stay immutable.

## Scope

Complete the selected remaining F01 record/encoding seam: explicit Conversation
creator/owner/participants/visibility; immutable branch/turn/message/history cuts;
separate read/append/branch/share/revoke consumption; Memory authority/owner/scope,
provenance, source-cut and session/reuse bindings for store/retrieve/merge/reuse/export.
Memory history has an explicit ordered message-to-source mapping so repeated content
references retain their distinct message occurrences.
Implement a detached expected-current model with exact owner predicates, immutable
claims, replay and atomic result construction. Conversation/Memory creation inputs
are synthetic governed fixture seeds; no new domain lifecycle is invented.

Implement executable composition adapters: Conversation/Memory to CT07 derived
source cuts preserving exact content and provenance, and actual CT06 trace replay
to CT07 execution/checkpoint/observation projections through exact CT08 source
bundles. Verify correspondence before a CT07 recovery/observation check; do not
reinterpret a provider observation, partial output or cursor as execution truth.
A finite CT06 cut adapter binds the complete bundle Digest; it is not a new fact
family or an issued protocol. Test real old model inputs/outputs, not matching flags.

## Non-goals

No BP03 privacy/consent/authorization/retention/export implementation, provider or
stream lifecycle, live trust service, content database, physical effects, durable
CAS/crash proof, full Contract acceptance/Gate or Application. No r26 candidate
migration or automatic public compatibility. This closes a bounded F01 encoding
and composition slice, not all cross-domain executable authority schemas.

## Applicable inputs

Root AGENTS, STATUS/index, CT07 closeout, CT00 encoding and F01 inventory as a
planning guide. Sole architecture is accepted r27:
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`.
Blueprint Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`;
authority `veronica-repository-owner`; acceptance identity
`aa65ed48-1462-4711-990a-7f85ee1ee00a`; record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Consume member02 and ADR-BP01-004..009; member04 authorization/non-expansion;
member06 Conversation/Memory privacy and classification/handling direction;
member07 content interpretation; member08 recovery/observation; member11 encoding.
The launcher verifies the complete accepted package and exact implementation inputs.

Reuse CT07 launcher (SHA-256 `e1068970c2585768a232cc3ea78c3e30e9943814bba954f06f8d2ce159ad5dc3`),
CT07 checker `62d09c7d2d069e0465e505e9462b8e0c1786ed335c6b7daa306e0024cd4bdaf0`
and schema `f0a45ada3bd5069c211b26ef33e5ae30bf1bf1b9e6f418f55820e1d26be18950`;
CT06 checker `b295a895eea62cbcdeb031ab38e5a6733901d74f70a960f7ea0aba5eb2d352cd`
and schema `7ea437cfe9d68a617b8ee95c24711b436f216933bc618e333979145d6e1309c2`.
Fixture-only reuse of CT06 tests `f190730cf70d0d18d0742d3d2800c4223b808dd5a18f4342f5520cc9fd204e4d`
and CT07 tests `984e4a3c5038356ab102b5cb89b0e04cc0c6fabf19467ff488a361b9f4780ce9`.
Their original expected outcomes remain tests, never architecture inputs.
Transitive admitted CT01/CT02 strict JSON/JCS, schemas, CPython3.13.16 and eight-package
runtime pins remain unchanged. All pins are file content hashes, not Git authority.

## Alternatives and encoding

Reuse admitted JSON Schema/JCS/strict loaders and the already reviewed CT06/CT07
models. A conversation framework, vector database or policy engine would not supply
missing owner facts and is unnecessary for finite fixture correspondence. Custom
code only implements domain records, pure comparisons and explicit adapters. Native
CT07 definitions are preserved exactly inside the new offline schema. Source and
owner decisions remain distinct. No new package or general serializer is added.

## Ownership and exact write allowlist

One writer owns these fourteen files:

- plans/CT08_CONVERSATION_MEMORY_AND_F01_COMPOSITION.md
- plans/contract_foundation/CT08_REVIEW.md
- STATUS.md
- plans/README.md
- spec/contract/candidates/conversation_v1/README.md
- spec/contract/candidates/conversation_v1/ENCODING.md
- spec/contract/candidates/conversation_v1/catalog.json
- spec/contract/candidates/conversation_v1/schemas/conversation.schema.json
- spec/contract/candidates/conversation_v1/fixtures/cases.json
- spec/contract/candidates/conversation_v1/run.py
- spec/contract/candidates/conversation_v1/validate_conversation.py
- spec/contract/candidates/conversation_v1/compose_f01.py
- spec/contract/candidates/conversation_v1/tests/test_conversation_contract.py
- spec/contract/candidates/conversation_v1/tests/test_composition.py

Owned scratch: exclusively created `plans/contract_foundation/.checks/ct08-*`
children, removed after use. Preserve unrelated `.f4-research-capture-parent/`.

## Phases and validation

1. Index plan, lock accepted inputs and ownership.
2. Implement records, actions, source adapters, execution/checkpoint correspondence
   and positive/adversarial fixtures.
3. Current/no-Git verification, exact local candidate commit, independent security
   and semantic review/correction, then repository closeout.

Require diff/show --check, exact paths, UTF-8/LF/final LF, syntax and local links.
Check exact source/tool pins and accepted r27. Test actor/author/owner separation,
participant non-grant, ordered immutable history, branch/source mismatch, current
privacy and action binding, races/replay/identity reuse, source/session/scope drift,
Memory provenance and non-expansion, unbound-row poisoning and detached results.
Composition negatives cover content/provenance drift, wrong execution/cut/checkpoint,
stale recovery, second continuation, fencing, unknown migration/effects and event
non-authority. No-Git export contains only r27 plus pinned helpers and admitted tools.
Run unchanged CT06/CT07 regression once; repeat only for correction-related concerns.

## Verification and review

Current and no-Git execution pass 10 action scenarios and 72 tests. CT06 regression
passes 54 transitions / 41 tests; CT07 passes 12 scenarios / 78 tests. All admitted
inputs are unchanged and owned export scratch is removed. Three initial Major
findings are closed. Final independent security and semantic rereviews each report
0 blocker / 0 major / 0 minor. The implementation and corrections are committed;
this closeout changes only the plan, review record, STATUS and plan index. See [review record](contract_foundation/CT08_REVIEW.md).

## Stop conditions

Stop affected successor work for authority gaps, input drift, unapproved side
effects/dependencies, failed required review or scope change. Correct in-scope
findings with new commits; update this plan before any material scope change.
Do not fill missing BP03/BP04 meanings with new authority or false fixture success.

## Rollback

Preserve existing inputs and reviewable diffs; use explicit new commits, never
rewrite shared history. Remove only owned temporary files.

## Deviation

None. This work adds an executable finite composition seam, not a runtime transaction
spanning different owners. Predicate truth/currentness remains supplied test input.

## Remaining risk

Detached fixture success cannot prove authentic issuance, real authorization,
revocation, visibility, concurrency or durability. Full F02-F11 owning definitions,
complete Contract conformance/packaging/acceptance and Application remain. F01
integration with those owners must replace the finite oracle with exact validated
inputs; it cannot treat repository review as a platform Gate.
