# CT12 Transformation lifecycle and semantic completion

## Status and authorization

`accepted / transformation-lifecycle-completion-slice-closed`. All three phases
are complete; this slice has zero remaining actions. The owner authorized repository
implementation, verification, independent review and local commits. Push remains
deferred. The clean execution baseline is locked only in task context.

## Scope and phases

1. Lock accepted r27 inputs, index this plan, and define the finite composition.
2. Implement F02.5 as an unissued Contract candidate: logical Transformation
   identity, immutable operation revisions, expected-absence/current mutation,
   exact payload replay, explicit source/target/order/omission/loss obligations,
   and independent BP02 completed/failed/cancelled/unresolved decisions.
3. Validate current/no-Git scenarios and tests, upstream regressions, source pins,
   paths/text/links and Git checks; commit the candidate, independently review its
   security and semantics, correct findings and commit closeout.

## Non-goals

No live transformation, parser, model or Provider invocation; no storage,
authorization issuance, physical dispatch/delivery/cleanup, new dependency,
Blueprint change, feasibility rerun, full Contract issuance or Application.
The fixture profile is bounded, detached and synthetic, not production freshness,
authenticated authority or durable concurrency. Partial output never grants
eligibility. BP01 alone owns subsequent Context consumption.

## Applicable authority and inputs

Root AGENTS, current STATUS and plan index apply. Sole architecture input is
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`:
Blueprint Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Lock member03 Transformation section and F6, ADR-BP02-006-R1, member00 canonical
rules, member02 Context derivation, member04 authorization, member06 handling,
member07 directed predicates and member08 immutable facts and normalized outcomes.
Verify the complete accepted package and exact source projections at startup.

Reuse pinned CT01 JSON/JCS, CT02 lineage/scope/actor, CT07 record primitives,
CT11 Artifact history and source validation, and CT10 Provider binding-use
validation (which includes CT09 identity/scope checks). Existing candidate bytes,
Blueprint and admitted CPython 3.13.16/eight-package tools remain unchanged.
The F02.5 inventory is a guide, not architecture authority.

## Alternatives, composition and ownership

The admitted JSON Schema/JCS mechanisms cover generic validation. Workflow
frameworks and Provider SDK completion callbacks cannot supply BP02 semantic
authority. Custom code is restricted to the domain transition oracle and exact
composition adapter. No execution framework or new dependency is warranted.

CT12 consumes replay-validated CT11 immutable Artifact revisions or exact CT11
source records as admitted immutable content references, plus current source
inputs. CT10 binding-use supplies exact capability surface, provider binding,
scope, actor reference and lifecycle prerequisites, without dispatch grants.
BP03 owns the directed action/purpose/current-input assertions. BP04 alone owns
normalized dispatch observations; unknown/possibly-dispatched cannot authorize
semantic completion. Outputs retain exact CT11 revisions and explicit partial
status in CT12, without changing CT11 records or issuing eligibility.
Finite same-operation revisions preserve logical identity and lineage; intended
changes must be explicit and reauthorized. Historical replay is not new use.

The main agent is sole writer. Independent reviewers are read-only, receive the
exact candidate commit, and must not create subagents. Tracked allowlist:

- plans/CT12_TRANSFORMATION_LIFECYCLE_AND_COMPLETION.md
- plans/contract_foundation/CT12_REVIEW.md
- STATUS.md
- plans/README.md
- spec/contract/candidates/transformation_v1/README.md
- spec/contract/candidates/transformation_v1/ENCODING.md
- spec/contract/candidates/transformation_v1/catalog.json
- spec/contract/candidates/transformation_v1/schemas/transformation.schema.json
- spec/contract/candidates/transformation_v1/fixtures/cases.json
- spec/contract/candidates/transformation_v1/run.py
- spec/contract/candidates/transformation_v1/validate_transformation.py
- spec/contract/candidates/transformation_v1/tests/test_transformation_contract.py

Owned scratch: `plans/contract_foundation/.checks/ct12-*`. All manual Python
launches use -I -S -B. Preserve admitted tool and cache bytes during no-Git copying.

## Validation

Cover all six member03 F6 scenarios; explicit BP02 completion versus observations;
missing/partial outputs; unknown transport and reconciliation; source/target/
Digest/length/lineage/representation/order/omission/lossiness drift; expected-head
races and idempotency payload conflicts; stale/conflicting/revoked predicates and
Provider lifecycle; cross-scope actors and substitutions; immutable historical
replay/recovery, rejection atomicity, detached outputs and bounded inputs.
Run CT12 current/no-Git fixtures/tests plus CT11 and CT10 regression tests. Validate
both actual upstream adapters, not Boolean substitutes. Freeze a candidate for two
independent security/reliability and semantic reviews. Verify final combined bytes.

## Stop conditions and rollback

Stop affected work for authority gaps, upstream/tool lock drift, unclosed required
review, unverifiable state, unapproved effects or material scope/input changes;
update this plan before dependent writes resume. Preserve reviewable diffs and
unrelated work. Correct committed work using new commits, never rewritten history.
Remove only owned scratch after checks.

## Verification, deviations and remaining risks

Plan/input and implementation phases complete. Current/no-Git isolated execution
passed 8 scenarios and 39 tests. CT11 37-test and CT10 43-test regression passed.
Source pins, 12-path allowlist, actual paths, text/local links, syntax, protected
inputs and Git diff checks passed. Initial independent review found one Major:
unproduced optional target heads were not rechecked at decision/consumption;
and one Minor: stale next-action wording in the plan index. Corrections add
all-target current validation and decision/consumption regressions, and align the
current index. Corrected current/no-Git execution passed 8 scenarios and 42 tests;
changed paths, text/local links, syntax and Git checks passed. Upstream bytes are
unchanged, so the passing CT11/CT10 regression evidence still applies. Both final
independent security/reliability and semantic re-reviews returned
0 blocker / 0 major / 0 minor. All findings are closed. Reviewers were read-only
and confirmed no running commands or scratch; owned no-Git scratch is removed.
Reviewer configuration was gpt-6-sol/xhigh; actual runtime model metadata was not
exposed. Final status/index/review updates passed submitter path/text/link and Git
checks; reviewed candidate code is unchanged. No scope
deviation. Finite synthetic owners do not authenticate production decisions,
establish remote freshness, prove semantic quality of arbitrary transformations,
perform delivery or qualify the full Contract. Next is separately indexed F02.6
Skill content identity/classification, locked to r27 member03 Skill/F7 and
ADR-BP02-007-R1; BP03 safety and F08 installation/activation/interoperability remain
separate owner work. F03-F11, full owner composition and Application remain future
work. Local commits remain unpushed. See [CT12 review](contract_foundation/CT12_REVIEW.md).
