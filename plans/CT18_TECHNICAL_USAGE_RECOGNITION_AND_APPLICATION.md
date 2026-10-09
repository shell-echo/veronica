# CT18 Technical usage recognition and Entry application

## Status and phases

`accepted / technical-usage-recognition-application-slice-closed`. All three phases
are complete; this slice has zero remaining items. Owner authorization covers implementation,
verification, necessary independent review and local commits; push is deferred.
Execution baseline is locked in task context from the clean current HEAD.

1. Lock accepted architecture, finite profile and ownership; index this plan.
2. Implement and verify operation projection, source registration, recognition,
   immutable original Entry and atomic BP04 application/reconciliation.
3. Run current/no-Git tests and reused upstream regression, independently review
   the exact candidate, close findings and record acceptance.

## Authority and scope

Sole architecture: accepted `veronica-blueprint-kernel-v1-revision-0027`, Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`, authority
`veronica-repository-owner`, AcceptanceRecord `aa65ed48-1462-4711-990a-7f85ee1ee00a`,
record Digest `sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Lock member05 accounting authority, shared identity, technical operation/source,
recognition/application, directed BP04 and failure obligations; ADR-BP03R1-001-R1;
member00 identity, member01 fact/atomic ownership, member08 immutable/current and
publication rules. The entire accepted package and precise projections are checked.

BP01 retains execution facts. BP03 owns operation authorization. BP03R1 Usage
Accounting Authority owns accounting projections, registered observations and
recognition decisions. BP04 applies the exact authorized Entry, idempotency claim
and current application watermark atomically, and owns uncertainty convergence.
Provider/SDK/telemetry/invoice/RuntimeRecording/Audit/operator data are observations.
Commercial billing, Budget and Settlement authorities remain distinct.

## Design and alternatives

Reuse admitted JSON Schema/JCS and actual CT15 authorization replay/evaluation;
no dependency or operational backend is introduced. Generic telemetry processors
normalize observations, database transactions can persist records, and accounting
libraries represent numbers; none defines Veronica recognition authority or the
directed BP03R1/BP04 boundary. The custom code is the finite domain oracle only.
Storage, SDK, ledger product and Application selection remain deferred.

The finite profile admits authenticated principal actors, an explicit protected
BP02 Provider/attempt context, and operations whose CT15 authorization requires
neither Approval nor Credential. The actual CT15 evaluator must validate a current
authorized decision before one immutable projection is issued. This projection
does not prove dispatch or usage. Historical authorization is retained as provenance;
accounting recognition does not reauthorize execution or require that execution
authorization remain unexpired forever.

Protected accounting authority, exact request policies, dimension/unit revisions,
operation-commitment knowledge and open Settlement applicability are separate inputs.
Only direct exact-unit quantities with canonical nonnegative integer coefficients
and an explicit unit scale are admitted; conversion/aggregation/normalization and
negative adjustments are deferred and fail closed. Zero quantity is not a no-usage
attestation. Unknown commitment or Settlement status prevents a positive decision.

Source registration retains non-recycled source identity/revision, class, collector,
raw Digest, provenance, duplicate/conflict keys and observation/received cuts. Exact
duplicates resolve to one registered observation; incompatible duplicate payloads
reject. Recognition must bind the complete registered set for its operation and
occurrence; conflicting quantities cannot be selected away. One allowed original
per semantic occurrence is retained across retries and recovery. Negative decisions
may gain explicit expected-current successors; an allowed decision cannot be
replaced by another original. Later evidence remains preserved for future adjustment.

BP04 uses immutable attempt/application states. A synthetic applied result creates
the exact original Entry, application claim and occurrence-scoped watermark in one
staged transition. Unknown quarantines the same decision; only exact protected BP04
reconciliation may resolve it. A proven not-applied result permits retry of the same
decision. No retry changes the quantity, unit, sources, kind or semantic identity.
There is no physical asynchronous writer here: the applied outcome is the finite
atomic application point. Full durable A/B/C-path implementation remains deferred.

## Non-goals

No Blueprint changes, changes to prior candidates/tools, real Provider calls,
network, installations, feasibility reruns, live authority authentication, durable
storage or concurrency. No F04.2 correction/reversal/late-original, normalization,
Budget, closure/reopen/finalization/no-usage decision, aggregate ledger balance,
Application, platform Gate or production/financial correctness claim.

## Ownership and allowed paths

Main owns core design, implementation and integration. A bounded test-only writer
may own the test file and fixture index after explicit task-context handoff. Reviewers
write no files and create no subagents. All manual Python uses `-I -S -B`.

- STATUS.md
- plans/README.md
- plans/CT18_TECHNICAL_USAGE_RECOGNITION_AND_APPLICATION.md
- plans/contract_foundation/CT18_REVIEW.md
- spec/contract/candidates/usage_v1/README.md
- spec/contract/candidates/usage_v1/ENCODING.md
- spec/contract/candidates/usage_v1/catalog.json
- spec/contract/candidates/usage_v1/schemas/usage.schema.json
- spec/contract/candidates/usage_v1/fixtures/cases.json
- spec/contract/candidates/usage_v1/run.py
- spec/contract/candidates/usage_v1/validate_usage.py
- spec/contract/candidates/usage_v1/tests/test_usage_contract.py

Owned temporary exports/scripts stay under `plans/contract_foundation/.checks/ct18-*`
and are removed at completion. No upstream candidate, Blueprint or tool bytes change.

## Validation and stop conditions

Cover real CT15 positive/negative authorization, references not granting usage,
observation duplicates/conflicts/complete source set, exact dimensions/units/scales,
scope/actor/operation/provider binding, missing/unknown/stale/omitted observed inputs,
three recognition outcomes, zero non-authority, expected absence/current races,
same-payload replay and conflicting replay, unknown quarantine/exact reconciliation,
not-applied retry, no replacement semantic decision, atomic Entry/claim/watermark/
publication failure, detached recovery and closed bounded schemas.

Run current/no-Git tests and scenarios, CT15 regression, exact source/tool checks,
actual paths, UTF-8/LF, local links, syntax and `git diff --check`. Security/reliability
and semantic reviewers inspect an exact candidate commit after writers stop.
Stop affected work on authority gaps, input/tool drift, unsafe effects, unclosed
findings or unprovable state; update this plan before material scope changes.

## Rollback, deviations and remaining risks

Preserve reviewable diffs; repair committed work with explicit new commits, not
history rewrites. No deviations currently. Corrected current/no-Git each passed 73 tests and
23 scenarios. CT15 61 tests/14 scenarios passed; earlier candidate/tool/Blueprint
bytes are unchanged. No-Git verification used 217 byte-identical spec files and the
same separately checked admitted tool root, without copying an environment. Owned
scratch is removed. Initial semantic review concluded 0/0/0. Initial security review found one
Major: replay of an unchanged historical request could fail after unrelated
lineage additions because live continuity ran before replay lookup. Repair separates
static envelope/schema/source/payload validation from new-request current-state
validation; history lookup does not bypass byte binding, and new requests still
require all continuity checks. Regression and current/no-Git revalidation passed.
Security/reliability and semantic independent re-reviews each concluded
0 blocker / 0 major / 0 minor and closed the finding. Each reviewer independently
ran all 23 scenarios; no open findings remain.
Synthetic protected inputs cannot prove
real authentication or complete external knowledge. Serial transactions do not prove
durability, distributed concurrency or reliable physical recovery. F04.2 and later
accounting rules, complete owner composition, full Contract and Application remain
separate work, without a fixed number of remaining implementation steps.
Next is an independently indexed F04.2 correction, reversal and late-original
slice under accepted r27 member05 and ADR-BP03R1-001-R1. Reopen remains a Settlement
authority input; a late original must not fabricate a correction predecessor.
