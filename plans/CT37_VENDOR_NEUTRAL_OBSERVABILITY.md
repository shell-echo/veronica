# CT37 Vendor-neutral observability

## Status and phases

`accepted / observability-slice-closed`. F07.8 has zero remaining slice items.
Scope/authority, finite implementation, corrected current/no-Git validation and
necessary independent review of the exact committed candidate are complete. Main
owned core/integration, inspected all tests and implemented the final encoding
correction after test ownership returned. All commands ended. Local commits are
authorized; push is not. See the [review record](contract_foundation/CT37_REVIEW.md).

## Authority and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member08 Observability policy and telemetry non-authority, immutable/current
discipline and failure obligations; ADR-BP04-008-R1; member00 canonical/lineage rules;
member01 fact ownership, writer exclusions and information layers; member04
authorization contraction; member05 identity, dimensions and Entry application;
member06 authority allocation, retention, redaction and export. Complete accepted
package validation is mandatory in the isolated launcher.

Observability Policy Authority owns versioned observability profiles/policies.
Each declared producer owns only its stream. BP03R2 redaction/export, Data Handling,
Data Lifecycle and BP03 final authorization remain distinct protected current
inputs, never issued by telemetry. CT18 is a byte-pinned implementation reuse input,
not an architecture source. Only actual applied immutable Entry projections are
consumed, never a computed balance, current adjusted total or settlement claim.

## Scope and finite design

One fixed Principal lineage, up to four producers/streams and sixteen declared
correlation contexts cover WorkOrder/AgentRun, model and non-model invocation,
transformation, Sandbox/resource, wait/resume, callback/poll and Artifact delivery.
Governed context refs form a parent/link DAG independently of observation presence.
External trace/span/log/metric IDs are optional protected attributes, not identities.
Model-only attributes are optional. Latency intervals retain their category and
clock/epoch endpoints; only same-clock, same-epoch nondecreasing ticks yield duration.

Policy successors use exact expected-current CAS and bind profile, propagation,
sampling, field selection, export, queue/drop, retention and timeout bounds.
Five distinct protected input roles bind each exact projection, source cut, scope,
destination/recipient, representation/backend schema, classification sequence and
policy. Successors/revocation are explicit; missing, negative, stale or mismatched
inputs fail closed before queueing and again before export. A narrow already-redacted
projection is admitted; this slice does not issue BP02 transformation completion.
Policy/guard updates invalidate affected queued eligibility. Bounded backpressure,
sampling, timeout and backend failure only change telemetry diagnostics.

At most 64 commands, 32 observations and 512 finite facts; no network/physical export.
History reconstruction, complete-payload idempotency and staged local commits cover
both failure windows. Logical queue expiry does not prove physical deletion of
history. All input/history retention is a protected local fixture premise; production
retention across copies requires the actual data-lifecycle owner.

Actual CT18 source/auth/usage histories are reconstructed and compared to live owner
state before read-only Entry projection. Multiple dimension/unit entries remain
separate. Disagreeing reported usage is diagnostic only. No API writes execution,
authorization, accounting, Audit, Recording, PlatformEvent or any upstream model.

## Reuse and alternatives

Reuse the admitted JSON Schema/JCS tools and canonical/lineage primitives plus CT18
Entry issuance/read paths. Compare the Blueprint-listed OpenTelemetry/OTLP and
tracing/LLM backends: they provide propagation, buffering and backend representation,
but cannot supply Veronica authority, BP03 current export checks or usage semantics.
CT25's exact export/data/authorization composition was inspected; its single Memory
context does not represent these telemetry boundaries. Its separation informs reuse
assessment, not a claim of full CT25 integration. Implement only the missing finite
semantic oracle; no SDK/backend/protocol version is selected, downloaded or upgraded.

## Non-goals

No upstream/Blueprint/tool/environment edits, feasibility reruns, actual SDK or OTLP
interoperability, backend deployment, real export, arbitrary redaction/DLP, complete
CT22-CT25 gateway or lifecycle integration, runtime clock synchronization, current
CT19 balances, ReliabilityProfile, full Contract, Application or maturity claims.

## Paths and writers

Main owns core/design/integration and documentation. A scoped implementation agent
may exclusively own tests/fixtures; reviewers are read-only and create no children.
Whitelist:

- STATUS.md
- plans/README.md
- plans/CT37_VENDOR_NEUTRAL_OBSERVABILITY.md
- plans/contract_foundation/CT37_REVIEW.md
- spec/contract/candidates/observability_v1/README.md
- spec/contract/candidates/observability_v1/ENCODING.md
- spec/contract/candidates/observability_v1/catalog.json
- spec/contract/candidates/observability_v1/run.py
- spec/contract/candidates/observability_v1/validate_observability.py
- spec/contract/candidates/observability_v1/schemas/observability.schema.json
- spec/contract/candidates/observability_v1/tests/test_observability_contract.py
- spec/contract/candidates/observability_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct37-*` only.

## Verification

Check physical paths/no symlinks, exact whitelist, JSON/AST/local links and diff checks.
Use existing admitted Darwin arm64 tools; every manual Python uses -I -S -B.
Run current and no-Git identical-byte tests/fixtures, original tool root separately,
without copying an environment; run unchanged CT18 regressions. Required coverage:
all correlation boundaries, missing/sampled parent, cross-lineage/cycle/external-ID
rejection, optional model attributes, clock domains, policy CAS/idempotency,
five-role currentness/redaction/no-export/route/payload/metadata drift, queued
revocation/expiry, queue saturation and backend failure, unchanged actual usage
under sampling/loss/disagreement, state tampering and both commit windows.
Independent security/reliability and semantic reviewers inspect an exact immutable
candidate Commit. Findings must close before acceptance; final combined bytes are
the subject of verification, not the sum of delegated test claims.

## Stop, rollback, deviations and risks

Stop affected work on input/authority drift, unexpected edits, invalid tools/evidence,
or unresolved necessary review. Material scope/input changes update this plan first.
Preserve reviewable changes; rollback via a new explicit commit, never reset/history
rewriting. No deviation recorded. Protected complete current owner inputs, synthetic
correlation bindings and finite in-memory serialization are explicit limits; rejected
input is not a durable knowledge update. Actual export gateways must ensure complete
current inputs and cannot present an older cut after a rejected revocation.

Corrected current/no-Git validation each passed **34 tests / 34 scenarios**;
unchanged CT18 **73 tests** passed. Seven strict terminal-encoding locations have
positive and negative coverage. All **373** runtime files matched candidate, source
and export before/after execution. Physical paths, AST/JSON, local links and diff
checks passed. Final independent security/reliability and semantic reviews each
reported **0 Blocker / 0 Major / 0 Minor**. No finding or slice item remains open.
Owned exports were cleaned and test/reviewer processes ended. Blueprint, upstream
candidates, tools and admitted environment stayed unchanged.
Next independently plan F07.9 ReliabilityProfile
under member08 and ADR-BP04-009-R1. Full Contract and Application remain unfinished.
