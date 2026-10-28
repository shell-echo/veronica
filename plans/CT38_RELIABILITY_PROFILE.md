# CT38 ReliabilityProfile

## Status and phases

`accepted / reliability-profile-slice-closed`. F07.9 has zero remaining slice items.
Authority/scope, finite implementation, corrected current/no-Git verification and
independent reviews of the exact committed candidate are complete. Main owns final
integration and inspected the full combined implementation/tests. Test writer returned
ownership before main's two regression additions. All commands ended; local commits
are authorized, push is not. See [review record](contract_foundation/CT38_REVIEW.md).

## Authority and ownership

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Inputs: member08 ReliabilityProfile, common immutable/current discipline and failure
obligations; ADR-BP04-009-R1; member00 canonical/lineage/applicability rules; member01
fact ownership, writer exclusions and information layers. The isolated launcher
validates the complete accepted package. CT07/CT02 pinned helpers are implementation
reuse only, not new architecture authority.

Reliability Profile Authority alone issues profiles and evaluations. Protected
measurement-source inputs own only their immutable measurements and complete source
cuts. Referenced BP02 identities, workload/data/policy definitions and their currentness
are fixture premises, not issued by CT38. Product/Tenant/Principal lineage is validated
through the actual CT02 snapshot. All references are exact; no alias resolution.

## Scope and finite design

One protected exact Principal scope and Capability/Profile/Binding, execution/resource
class, region/failure-domain, workload/data constraints. One profile identity, immutable
revisions with expected-absence/predecessor CAS, active/revoked state and validity.
Known referenced-input revisions cannot move backward. Profiles bind failure model, same-clock/epoch measurement window, availability definition,
policy and the accepted architecture plus this exact unissued Contract candidate input.
Up to sixteen explicit candidate scalar obligations cover availability, RTO, RPO, queue,
recovery, cleanup, capacity, operability and required fixtures. Each names a versioned
definition/unit, minimum or maximum integer threshold. These are declared finite test
rules, never universal SLO definitions or promises; fixture/operability obligations use
explicit binary completion, not telemetry-based inference.

Protected complete source-cut successors bind the exact profile/subject/window/input
and all included immutable source-fact or governed Recording measurements. Source
payload Digests, order and source predecessor are checked. A complete successor for
the same exact profile must retain every measurement already accepted for that profile,
including observations in incomplete cuts; known conflicts cannot silently disappear.
This finite slice has no measurement-withdrawal/correction protocol. Missing, unavailable,
conflicting or incomplete-window required measurements produce `unknown`; with complete
unambiguous measurements any missed target produces `not_satisfied`, otherwise
`satisfied`. Unknown takes precedence over a known failed target as required by the ADR.
Evaluations have their own CAS lineage. Profile/source-cut changes, or clock advancement past profile expiry, invalidate
positive consumption immediately; observation ingestion never rewrites an evaluation.
Consumers must match every exact binding and unique current profile/evaluation/cut.

At most 64 commands and 512 local facts; complete-history reconstruction, typed state
integrity, payload-bound idempotency and staged crash-window simulation. Numeric fields admit exact integers only, including rejection
of integral Python floats before JSON Schema/JCS canonicalization. Protected clock
has one epoch, no global clock ordering. Input ingestion and the local journal are a
finite oracle, not a distributed transaction, measurement instrumentation or real durable
store. Rejected input does not persist knowledge; a real adapter must never present an
older cut as complete after learning newer/conflicting evidence.

## Reuse and alternatives

Reuse the admitted JSON Schema/JCS/identity tooling and CT07/CT02 record and lineage
primitives. Blueprint-listed monitoring/OTLP backends provide observations but cannot
supply current authority, complete unsampled evidence or the Veronica CAS/applicability
boundary. Workflow engines and databases could provide durable state but do not define
ReliabilityProfile semantics. Only the missing finite semantic oracle is custom;
no SDK, backend, new package, infrastructure or Application dependency is selected.

## Non-goals

No accepted Blueprint/tool/upstream edits, TF00 reruns, external measurement execution,
real SLO/availability or recovery benchmark, full BP04 owner composition, new Gate,
EvidenceBundle, formal support, model/task quality, Artifact scenario correctness,
business cost, product evaluation, deployment/production approval or full Contract /
Application. Scalar evidence rules are limited to this candidate profile.

## Paths and writers

Main owns core/schema/catalog/launcher, architecture/integration and documentation.
A scoped implementation agent may own only tests/fixtures; independent reviewers read
exact commits and create no child agents. Whitelist:

- STATUS.md
- plans/README.md
- plans/CT38_RELIABILITY_PROFILE.md
- plans/contract_foundation/CT38_REVIEW.md
- spec/contract/candidates/reliability_v1/README.md
- spec/contract/candidates/reliability_v1/ENCODING.md
- spec/contract/candidates/reliability_v1/catalog.json
- spec/contract/candidates/reliability_v1/run.py
- spec/contract/candidates/reliability_v1/validate_reliability.py
- spec/contract/candidates/reliability_v1/schemas/reliability.schema.json
- spec/contract/candidates/reliability_v1/tests/test_reliability_contract.py
- spec/contract/candidates/reliability_v1/fixtures/cases.json

Owned temporary paths: `plans/contract_foundation/.checks/ct38-*` only.

## Verification

Physical/no-symlink path, whitelist, JSON/AST/local-link and diff checks. Existing
admitted Darwin arm64 environment only; manual Python always -I -S -B. Current and
no-Git identical-byte isolated tests/fixtures and unchanged CT02 helper regression.
Required cases: every target field, three evaluation outcomes, missing/conflicting/
wrong-window measurements, known-measurement omission and conflict retention, exact source integrity, wrong writer/scope/region/Binding,
profile/evaluation/source CAS, supersession/revocation/expiry, duplicate replay and
conflict, corruption/multiple heads, both commit windows, strict whole-string encoding,
no telemetry/TF00/quality or maturity grant. Independent safety/reliability and semantic
reviews inspect an exact committed candidate; close findings and validate final bytes.

## Stop, rollback, deviations and remaining risks

Stop affected work for authority/input/tool drift, unexpected writes, unverifiable
current source, invalid evidence or unresolved necessary findings. Update this plan
before material scope changes. Preserve reviewable diff; rollback by a new explicit
commit, never reset or history rewriting. No deviation. Source trust/completeness,
upstream currentness and measurement correctness are explicit protected fixture
premises; no live measurement authenticity or production recovery is proven.
Corrected current/no-Git each passed **38 tests / 38 scenarios**; unchanged CT02
regression passed **33 tests**. All **381** committed runtime files matched source and
export before/after execution. Physical paths, exact whitelist, JSON/AST, local links
and diff checks passed; owned exports were cleaned. The known-evidence omission Major
and main's integer-encoding correction are closed. Final independent security/reliability
and semantic reviews each returned **0 Blocker / 0 Major / 0 Minor**; no open finding.
A profile with retained unavailable/conflicting evidence remains conservatively unknown;
measurement withdrawal/correction is deliberately not modeled in this finite slice.

After CT38, independently index F08.1 Module lifecycle against member09 and
ADR-BP02R3-001-R1. Other remaining ownership rules/compositions, full Contract and
Application need their own plans; no fixed total step count is claimed.
