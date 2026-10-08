# CT13 Skill content identity and classification

## Status and authorization

`accepted / skill-content-classification-slice-closed`. All three phases are
complete; this slice has zero remaining actions. The owner authorized verification,
independent review and local commits. Push remains deferred. The clean execution
baseline is locked only in task context. No prior feasibility call is rerun.

## Scope and phases

1. Lock accepted r27 authority, current repository state and this indexed plan.
2. Implement F02.6 as a finite unissued Contract candidate: logical Skill identity,
   immutable package revisions, exact entry/dependency/content closure, raw byte
   Digests/lengths/provenance/lineage, governed classifier inputs and independent
   immutable declarative_only/executable_bearing/unresolved decisions.
3. Validate current/no-Git scenarios/tests, CT02 regression, source pins, actual
   paths/text/links and Git checks. Commit the candidate, independently review
   security/reliability and semantics, correct findings and commit closeout.

## Non-goals and owner boundaries

No real package parsing/import, classifier engine or content execution, live
download, external protocol selection, storage, new dependency, Blueprint change,
Skill safety/authorization issuance, installation/activation, interoperability,
admission, qualification, full Contract or Application. Classification feeds BP03
as an exact directed input; BP03 owns safety and F08 owns later lifecycle decisions.
All operational and maturity grants remain false, for all three classifications.

## Applicable authority and implementation inputs

Root AGENTS, current STATUS/index and CT12 closeout apply. Sole architecture input
is `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0027`:
Blueprint Digest `sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Lock member03 Skill content/F7, ADR-BP02-007-R1, member00 canonical identity and
lineage, member07 Skill safety and directed consumption, member08 immutable facts,
and member09 Skill lifecycle/interoperability boundary. The F02.6 inventory is a
guide, not an additional source of authority. Verify the accepted complete package
at startup and byte-pin exact source projections.

Reuse pinned CT01 strict JSON/JCS, CT02 typed lineage/scope/actor and CT07 detached
records. Preserve CT01-CT12, accepted Blueprint, tool lock and admitted CPython
3.13.16/eight-package bytes. Run only the admitted local validation environment.

## Design, alternatives and finite profile

JSON Schema/JCS and existing lineage primitives supply generic validation. Package
managers, archive libraries, file extensions and parser success cannot prove
governed content classification; installing a new parser or SDK would not close
this boundary. Custom code is limited to a bounded graph/manifest adapter and
transition oracle. Protected synthetic classifier observations provide behavior
evidence; the oracle validates exact coverage rather than pretending to classify
arbitrary bytes. No engine or protocol compatibility is selected.

New package revisions require a complete immutable content graph with exact entry
and dependency references, hashes, lengths, scope, provenance and source lineage.
They bind a governed classifier input without issuing classification. A missing
creation dependency refuses issuance; later missing/current-drifted package inputs,
conflicting or incomplete classifier coverage, newly observed references outside
the closed set and unknown behavior produce an explicit unresolved decision over
an existing immutable revision. This preserves revision integrity while expressing
unknown classification. No mutable URL or self-claimed manifest can close a graph.

Creation/revision and classification use expected absence/current, full-payload
idempotency and detached immutable histories. Reclassification may use a new exact
classifier input but never changes an old revision or decision. Current BP03 input
consumption rechecks the unique current decision and its exact content/classifier
coverage; it issues no safety or use grant. Equal bytes do not merge identities.
Finite supplied current views are not remote freshness or authenticated owners.

## Ownership and allowlist

The main agent is sole writer. Two independent reviewers are read-only, receive
the exact candidate commit and do not create subagents. Allowed tracked paths:

- plans/CT13_SKILL_CONTENT_IDENTITY_AND_CLASSIFICATION.md
- plans/contract_foundation/CT13_REVIEW.md
- STATUS.md
- plans/README.md
- spec/contract/candidates/skill_v1/README.md
- spec/contract/candidates/skill_v1/ENCODING.md
- spec/contract/candidates/skill_v1/catalog.json
- spec/contract/candidates/skill_v1/schemas/skill.schema.json
- spec/contract/candidates/skill_v1/fixtures/cases.json
- spec/contract/candidates/skill_v1/run.py
- spec/contract/candidates/skill_v1/validate_skill.py
- spec/contract/candidates/skill_v1/tests/test_skill_contract.py

Owned scratch is `plans/contract_foundation/.checks/ct13-*`. All manual Python
launches use -I -S -B. No-Git copies preserve admitted runtime/cache bytes.

## Validation

Cover all six F7 obligations: complete declarative closure; nested executable
behavior; outer/name/MIME/Importer/prior-execution non-authority; missing/mutable/
stale/conflicting/outside closure unresolved; content/classifier drift; no use or
maturity grants. Also test canonical manifests, bytes/Digest/length mismatch,
dependency reachability, scope/actor/reference substitution, exact classification
coverage, current ambiguity, CAS races, idempotency conflicts, negative successors,
historical replay versus new consumption, recovery, detached results, rejection
atomicity and bounded resources. Run current/no-Git fixtures/tests and CT02 typed
lineage regression. Reuse unchanged upstream evidence where relevant.

## Stop conditions and rollback

Stop affected work for authority gaps, input/tool drift, unclosed necessary review,
unverifiable state or unapproved effects. Update this plan before material scope,
input or validation changes. Preserve reviewable diffs and unrelated work. Correct
committed work with new commits, never rewritten history; clean only owned scratch.

## Verification, deviations and remaining risks

Plan/authority and implementation phases complete. Current/no-Git isolated execution
each passed 8 scenarios and 45 tests; CT02 33-test regression passed. Source/package
and tool checks, 12-path allowlist, actual paths, text/local links, syntax, protected
inputs and Git checks passed. Initial semantic review found one Major: an observed
higher input record could be omitted after an unresolved decision, because only
current refs advanced persistent version knowledge. The main writer independently
reproduced it. Correction records every supplied row's highest revision and adds
classifier/content/observation omission, restart and real-successor recovery tests.
Corrected current/no-Git execution each passed 8 scenarios and 48 tests; paths,
text/local links, syntax and Git checks passed. Upstream bytes are unchanged;
the CT02 regression evidence still applies. Initial security review found no
additional issues. Both final independent security/reliability and semantic
re-reviews returned 0 blocker / 0 major / 0 minor. The Major is closed. Each reviewer
ran the corrected 48 tests and 8 scenarios and confirmed no writes, scratch or
running commands. Reviewer configuration was gpt-6-sol/xhigh; actual runtime
model metadata was not exposed. Owned no-Git scratch is removed. Final status,
index and review metadata passed submitter path/text/link and Git checks without
changing reviewed code. No deviation. Finite coverage assertions cannot authenticate classifier identity,
prove arbitrary semantic behavior, production freshness, durable concurrency or
real installation/execution. Next is F03.1 Business projection and WorkOrder
admission; first index a separate plan and lock r27 member04 commercial projection,
WorkOrder admission and ADR-BP03-001-R1 inputs. Original commercial facts remain
BusinessApplication-owned; verified projections/admission are BP03-owned and BP01
consumes admission separately. Other F03-F11 work, full owner composition, complete
Contract and Application remain future work. Local commits are unpushed.
See [CT13 review](contract_foundation/CT13_REVIEW.md).
