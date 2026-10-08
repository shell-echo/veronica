# CT11 Artifact identity, promotion and delivery eligibility

## Status and authorization

`accepted / artifact-identity-eligibility-slice-closed`. All three phases are complete; this slice has zero remaining actions.
The owner authorized restoration, this next slice,
verification, independent review, corrections and local commits. No push is
authorized. The clean execution baseline is locked only in task context.

## Scope

Implement F02.4 as an unissued finite Contract candidate: logical Artifact identity,
immutable content revisions with exact Digest/length, representation observations,
source lineage/producer/creation decision, idempotent promotion requests and
independent immutable eligible/not_eligible decisions. Check expected absence or
current predecessor, preserve negative successors, and consume the unique current
eligible decision with fresh BP03 inputs at a delivery prerequisite seam.
Use a detached in-memory model and replayable bounded synthetic history; neither
the model nor its fixtures authenticate an authority or perform physical delivery.

## Non-goals

No transformation or Skill lifecycle, storage backend/deduplication, actual scan,
BP03 policy/authentication/authorization issuance, BP04 transport/receipt/cleanup,
service, external I/O, feasibility rerun, new dependency, Blueprint change, complete
Contract issuance, Application or platform maturity claim.

## Applicable authority and implementation inputs

Read root AGENTS, current STATUS/index, REPOSITORY_HANDOFF, CT10 closeout and the
F02.4 inventory guide. Sole architecture is accepted r27 at
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`:
Blueprint Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, record `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Lock member03 Artifact section and F5, ADR-BP02-005-R1, member00 canonical identity
rules, member04 authorization ownership, member06 data handling, member07 scan and
directed consumption, and member08 physical delivery boundaries. Verify the complete
accepted package at startup and pin exact source projections in the candidate.

Reuse exact CT01 strict JSON/JCS, CT02 lineage/scope/actor validation, CT07 detached
record primitives and the CT02 isolated tool verification implementation. Preserve
CT01-CT10 and all accepted Blueprint bytes. Reuse the admitted CPython 3.13.16 and
eight-package environment offline; no-Git checks copy these exact inputs/tools.

## Alternatives and boundaries

The admitted JSON Schema/JCS and lineage helpers already implement the generic
validation mechanisms. Object-store metadata, content-addressed storage and
Provider SDK handles cannot supply BP02 logical identity or eligibility authority;
adding those frameworks would not close this slice. Custom code is limited to the
domain adapter and finite transition oracle. It uses typed synthetic BP03 assertions
with exact action/subject/purpose/current input binding and rejects conflicting
current assertions. Complete owner decisions and real freshness remain future work.

## Ownership and write allowlist

The main agent is the only implementation writer. Independent reviewers are
read-only and receive an exact candidate commit. Allowed tracked paths:

- plans/CT11_ARTIFACT_IDENTITY_AND_ELIGIBILITY.md
- plans/contract_foundation/CT11_REVIEW.md
- STATUS.md
- plans/README.md
- spec/contract/candidates/artifact_v1/README.md
- spec/contract/candidates/artifact_v1/ENCODING.md
- spec/contract/candidates/artifact_v1/catalog.json
- spec/contract/candidates/artifact_v1/schemas/artifact.schema.json
- spec/contract/candidates/artifact_v1/fixtures/cases.json
- spec/contract/candidates/artifact_v1/run.py
- spec/contract/candidates/artifact_v1/validate_artifact.py
- spec/contract/candidates/artifact_v1/tests/test_artifact_contract.py

Owned scratch is limited to `plans/contract_foundation/.checks/ct11-*`.
Restored ignored tool assets are local prerequisites, never tracked deliverables.
All manual Python launches use -I -S -B; preserve admitted tool/cache bytes.

## Phases and validation

1. Index plan; verify restored CT10 baseline; lock authority and ownership.
2. Implement closed schemas, exact source catalog, promotion/eligibility model,
   isolated launcher and positive/adversarial fixtures.
3. Validate current/no-Git fixtures/tests, CT10 regression, changed paths, source
   pins, text/links and Git diff/show checks; commit candidate, independently review
   security/semantics, correct in scope, and commit closeout.

Cover equal bytes across separate lineages; path/URL/receipt/scan non-authority;
Digest/length and representation/source mismatch; immutable identity/revision and
source rebind; same-key replay/conflict; competing expected-absence/current writers;
negative successors for withdrawal, quarantine, expiry, findings, retention expiry,
deletion and source revocation; stale/unknown/conflicting/cross-lineage predicates;
fresh transformed subjects; stale-positive replay; delivery prerequisite checks;
no mutation on rejection, detached results, bounded inputs and replay after restart.
Keep the 64 KiB primitive and 512 KiB envelope bounds before domain processing.

## Stop conditions

Stop affected work for authority gaps, input/lock drift, required review failures,
unverifiable state or unapproved effects. Update this plan before material scope,
input or validation changes. Repository acceptance does not issue Contract authority.

## Rollback

Preserve reviewable diffs and unrelated work. Correct committed work with a new
commit; do not rewrite history. Remove only owned scratch after verification.

## Verification, deviation and remaining risk

Restoration passed all 28 package checksums, nine lock/admission asset checks and
fresh local environment setup. CT10 isolated baseline passed 6 scenarios/43 tests.
Restoration initially used the verified offline handoff because HTTPS authentication
was unavailable. On 2026-10-08, owner-requested SSH verification and fetch succeeded
through ssh.github.com:443 with strict checking against the existing github.com
host-key entry. Both remote branches still match the handoff; no newer upstream
content requires integration. Local work remains unpushed. This status-only update
passed path/text and Git checks by submitter self-review; candidate bytes are unchanged.
Current and no-Git CT11 execution passed 8 scenarios and 37 tests. Restored CT10
current/no-Git passed 6 scenarios and 43 tests; CT09 regression passed 63 tests.
Both independent read-only security/reliability and semantic reviews of the exact
committed candidate returned 0 blocker / 0 major / 0 minor, with no open findings.
Source pins, 12-path allowlist, text/local links, syntax and Git checks passed.
Protected inputs are unchanged; owned validation scratch is removed.
The two reviewer roles were configured as gpt-6-sol/xhigh; actual runtime model
metadata was not exposed. No scope deviation. This finite slice is complete.
Next is a separately indexed F02.5 Transformation slice; its lifecycle and semantic
completion authority must be read from accepted r27 before implementation.
F02.6, F03-F11, full Contract composition and Application are separate future work. Finite assertions cannot prove production
freshness, authenticated owners, durable concurrency or physical delivery.

Full verification and review limits are recorded in [CT11 review](contract_foundation/CT11_REVIEW.md).
