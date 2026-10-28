# CT59 Conversation/Memory current privacy and retention consumption

## Status and phases

`accepted / conversation-governance-consumption-closed`. This slice has **0 remaining items**.
The plan was indexed before Contract writes. Phase A fixed CT08/23/24 current
interfaces and source coverage. Phase B implemented the finite directed consumer
and adversarial tests. Phase C validated current/no-Git copies, obtained exact
candidate nonwriter reviews and closed locally.
Implementation, verification, necessary independent review and local commits are
authorized. Push and external effects remain unrequested.

## Authority and applicable inputs

Sole architecture is accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, acceptance record `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Applicable inputs: member02 Conversation/Memory and immutable source semantics;
member06 authority map, directed classification/privacy/lifecycle/handling chain,
privacy and retention/hold/deletion sections; ADR-BP01-004-R1,
ADR-BP03R2-002-R2/003-R2; member00 lineage, member01 owner/transaction boundaries,
member08 immutable current/replay and member11 Contract encoding.

Read CT08, CT23 and CT24 plans and exact candidate code/schema/tests. Pin and reuse
the actual CT08 model, CT24/23/22/15 owners and transitive helpers. Their files and
accepted Blueprint/tool inputs remain unchanged. CT56 gaps and CT58 successor
records identify the work but do not define domain authority.

## Scope and ownership

Add an unissued `conversation_governance_v1` finite same-Principal composition:

- Consume actual unique current CT23 Conversation privacy and Memory use decisions
  before CT08 read/append/branch/share/revoke and store/retrieve/merge/reuse/export.
  Bind actor/owner/lineage/purpose, complete immutable source coverage, representation,
  exact asset or planned asset, destination/session and complete CT08 request.
- Consume current CT24 retention and hold inputs with matching source/classification
  coverage, policy, inventory and lifecycle owner current cut. Retention or hold
  never becomes access permission; no-retention/release never means deletion.
  Deletion/unknown lifecycle evidence cannot restore payload visibility.
- Preserve the one-way authority: actual privacy/lifecycle predicates precede the
  existing required handling/final authorization predicates and BP01 application.
  Other CT08 owner predicates stay explicit protected inputs; do not pretend CT24's
  deletion-only handling adapter is a general read/store authorization engine.
- Make observations of valid external owner cuts explicit and separate from BP01
  application so failed consumption cannot lose newer adverse evidence. Recovery
  must retain revision high-water, conflicts, retired classes and lineage/identity
  knowledge. Never create original consent, policy or lifecycle facts from a label.
- Historical idempotent outcomes are not fresh source access. Fresh read/reuse must
  revalidate current owners; failure leaves CT08 state and output uncommitted.
  Same-Tenant labels, participants, old Context/Memory copies and same bytes do not
  bypass privacy, retention or scope checks.

Main owns design, core, tests, integration and final acceptance. One scoped
implementation agent investigated CT24 read-only and now owns only `tests/fixtures.py`
to construct exact source fixtures. Two nonwriter reviewers inspect the same exact
candidate. No subdelegation or concurrent writes to shared files.

## Alternatives and non-goals

Reuse admitted JSON Schema/JCS, strict offline loaders, existing owner models and
unittest. A policy engine, TTL store or vector database cannot provide Veronica
owner facts, currentness or exact source mappings. A small versioned adapter is
needed for the existing type/projection mismatch; no new library or generic engine.

No real identity/consent authentication, legal policy choice, cross-Principal
handling expansion, actual content reads/exports/deletion, live datastore, durable
distributed transaction or runtime service. CT25 export eligibility, CT26/27 safety,
complete CT22/15 handling/authorization producer joins, CT30 publication and CT34
recovery stay separate owner work. No source/tool/Blueprint/AGENTS modification,
dependency installation, network or feasibility rerun. No complete Contract,
ContractArtifactGate, Application or production qualification claim.

## Write allowlist

`plans/CT59_CONVERSATION_MEMORY_PRIVACY_RETENTION_CONSUMPTION.md`, `plans/README.md`,
`STATUS.md`, `plans/contract_foundation/CT56_COMPOSITION_GAPS.md`,
`plans/contract_foundation/CT59_REVIEW.md`,
`spec/contract/candidates/conversation_governance_v1/`, and exclusively task-owned
`plans/contract_foundation/.checks/ct59-*`. Preserve every other tracked file.

## Verification

First prove real privacy/retention consumption followed by actual CT08 application,
then withdrawal/unknown and failed-attempt rollback negatives. Cover all ten actions,
same-principal bindings, planned target/source projections, repeated message contents,
actor/recipient/session/purpose/representation/classification substitution, old
policy/basis/retention/hold/current cuts, source conflicts, incomplete inventories,
deletion visibility, replay versus fresh access, CAS/late failure atomicity, detached
outputs and recovery. Test malformed bytes, resources and isolated/offline paths.

Run final current/no-Git fixtures/tests with exact admitted tools, CT08/23/24 and
affected CT22 regressions, unchanged source/tool hashes, actual paths/local links
and `git diff --check`. Every manual Python launch uses `-I -S -B`. Both independent
security/reliability and semantic reviews must close material findings.

## Stops, rollback, deviations and risks

Stop affected work for an authority gap, unprovable mapping/currentness, input/tool
drift, failed admission, missing required review or unapproved side effect. Update
this plan before changing scope, authority, verification or stop conditions.
Preserve reviewable changes; committed correction/rollback uses new explicit
commits, never reset or history rewrite. Remove only owned scratch.

The finite API separates owner issuance, explicit validated source observation,
and BP01 consumption. Consumption selects the model's stored current observation;
it cannot substitute a different database. A convenience attempt first records an
observation, then applies independently, so rejection cannot undo negative knowledge.
Observation validates structure, immutable bindings, lineage and revision knowledge;
it does not claim a positive complete inventory or decision eligibility. Those
checks occur through the actual owner consumption. A known current deletion intent
(authorized or denied) is inspected through CT24's read-only decision reevaluation,
not presented as a public denial receipt or physical completion. Any completion
decision blocks this finite full-payload source profile: partial/unknown physical
coverage needs a separate per-copy eligibility adapter. This does not declare
incomplete deletion to be completed.
The source adapter binds native source refs and their complete canonical payloads,
provenance, scope and representation to CT22 subjects and exact classification.
The requested operation binds the full CT08 request, including destination/session.
Memory store/merge destination is the exact `data.origin_session`; other Memory
uses select the top-level session. Share/revoke select the subject. Conversation
read/append/branch expose no separate native destination field, so their finite
local destination is an explicit projection of the complete request, not an
unbound external route. Seed-visible application identities are reserved against
reuse; previous read identities absent from a state-only seed require protected
history or a fresh identity namespace. Complete CT59 recovery retains its journal.
Retaining and reading do not acquire permission merely from a known retention/hold
outcome; all remaining handling/authorization predicates still apply. Protected original
source authentication, completeness, same-Principal scope, serial ownership and
separate handling/export/safety predicates remain limitations. An observation journal
is a finite currentness oracle, not a new source authority, consent registry,
production retention store or durable multi-owner transaction.


## Delivery and verification

All phases are closed. Current and no-Git tests each passed **38 methods**;
fixtures each passed the **31 core methods** (overlapping, not additive).
Original CT08/23/24/22 regressions passed **72/27/29/32** tests. The two semantic
Major findings were reproduced, corrected and closed; both final nonwriter
reviews are **0 Critical / 0 Major / 0 Minor**. All reviewer/fixture-agent commands
ended. All 549 original inputs remained unchanged; 558 runtime/source files and
the 1,504-file no-Git export matched before/after. Syntax, actual paths, local
links and `git diff --check` passed. No original candidate/tool/Blueprint changes, dependency
installation, external effects or push occurred. Local candidate and correction
commits preserve history; closeout changes ProjectControl documents only.

There is no scope or authority deviation. Review tightened the planned historical
identity and destination bindings. Protected history for seed-invisible prior
reads, current source authentication/completeness, handling/final authorization,
export/safety, physical copy eligibility and durable multi-owner operation remain
explicit limits. Next priority is a separate plan for the required current
CT26/27 safety consumption at BP01 entry points, including explicit selection of
the CT59 guarded read boundary for future Context use; CT30 and remaining owner
joins, full Contract conformance and Application stay open.
