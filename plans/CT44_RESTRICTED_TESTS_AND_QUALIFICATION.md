# CT44 Restricted tests and qualification

## Status and phases

`accepted / restricted-test-qualification-slice-closed`. F08.6 only, with **0 remaining
slice items**. Finite implementation, current/no-Git validation, independent review and
local closeout are complete. Delivery is locally committed and not pushed. Full Contract
and Application remain unfinished.

## Authority

Accepted `veronica-blueprint-kernel-v1-revision-0027`, Blueprint Digest
`sha256:512cccee277e01769339737c2bec5d4a507d50c578376d4be53e006ab43261fd`,
authority `veronica-repository-owner`, AcceptanceRecord
`aa65ed48-1462-4711-990a-7f85ee1ee00a`, record Digest
`sha256:a1249776b956fb20aa271fd44a624a5593f7825d0077b4088467a88ed7ddb895`.
Applicable inputs: member09 scope/common decisions, restricted test admission and
qualification, explicit initial zero public targets and required negative cases;
ADR-BP02R3-003-R1; member03 exact Profile/scope and Provider references; member00
identity/lineage; member01 sole writers/local transactions; member04 authorization and
Credential boundaries; member08 immutable heads and effect reconciliation; member10
Witness applicability, independence and result integrity; member11 Environment matching
and evidence integrity/authenticity/currentness. Actual CT39 package registration,
CT40 configuration schema and CT10/CT09 identity reuse are executable inputs, not authority.

## Scope and ownership

Test Admission Authority and Compatibility Qualification Authority use separate owner
journals. Admission binds immutable exact subject/configuration/binding/Profile, package
or service integration and source Digest, review references, synthetic purpose/fixture/data,
declared isolation/network/file/process/resource/Credential limits, exact EnvironmentRevision,
expiry and cleanup/reconciliation owners. Unknown or incomplete current required inputs
dominate refusal; complete conclusive negatives deny; all positive current inputs admit
only the restricted test. Formal admission and frozen public ports are not prerequisites.

The finite protected boundary supports one authenticated Principal scope and one stable
test-resource key per admission journal. Actual registered package content/dependency closure
is replayed without requiring installation/enabling/Provider activation, avoiding a test
admission bootstrap cycle. External-service source and current configuration remain protected
owner projections, with actual CT10 binding and CT09 Profile validation. No source bytes run.

Fresh consumption and local test-use intent revalidate the exact admitted subject, current
environment and independent BP03 operation authorization. A use intent reserves the resource;
unknown cleanup blocks another test and readmission under a changed subject. Independent
authorized BP04 reconciliation can release the reservation after trust/admission revocation.
It does not report a successful Witness or execute a test.

Exploratory reports bind the exact admitted source identity separately from implementation
provenance. Their admission proofs include same-execution authorized reservation and its
reconciled cleanup before fresh consumption. Registered package proofs also check the
declared Contract interface. CT39 private owner tokens remain adapter-local; verified domain
references and full proof prefixes retain exact continuity.

Qualification consumes the accepted explicit zero-target baseline: no positive per-Profile
decision or QualifiedExtensionPortCandidate is possible. With complete current applicable
inputs, an exact requested Profile is conclusively rejected as not-selected; missing or
unknown applicable inputs remain unresolved. Optional exploratory evidence submissions retain
exact implementation/admission/environment/consumer and per-obligation results, and are checked
without creating applicable extension Witness rows or waiving Kernel obligations. A report,
two fixture models, authentic failure or passing framework call never creates qualification.
Actual positive qualification with selected targets and independent real implementation
Witness remains dependent on a later accepted target revision and BP05 Contract composition.

## Alternatives and reuse

Reuse admitted JSON Schema/JCS, CT02 lineage, CT09/CT10 identity, CT39 inert package validation,
the CT40 configuration encoding and the reviewed isolated launcher. Package managers and
test-runner success flags do not own purpose-specific admission, current cleanup or BP05
qualification evidence. No framework, protocol or dependency is selected. The custom part
is a bounded finite owner oracle; it does not duplicate a live runner, signature verifier,
environment manager or package installer. No lock/environment/package change is needed.

## Non-goals

No Blueprint/upstream candidate/tools/AGENTS modifications, feasibility reruns, external
calls, credentials, actual code/network/file execution, real Witness/environment/Gate
issuance, new public target, formal admission (F08.7), live enforcement, durable distributed
storage, full Contract/Application, compatibility, deployment or production claim.

## Ownership and whitelist

Main owns architecture, schema/core, adapters and integration. A scoped implementation_agent
may own tests/fixtures after API handoff. Independent exact-candidate reviewers are read-only.
One writer per file; no child delegation.

- STATUS.md
- plans/README.md
- plans/CT44_RESTRICTED_TESTS_AND_QUALIFICATION.md
- plans/contract_foundation/CT44_REVIEW.md
- spec/contract/candidates/test_qualification_v1/README.md
- spec/contract/candidates/test_qualification_v1/ENCODING.md
- spec/contract/candidates/test_qualification_v1/catalog.json
- spec/contract/candidates/test_qualification_v1/run.py
- spec/contract/candidates/test_qualification_v1/validate_test_qualification.py
- spec/contract/candidates/test_qualification_v1/schemas/test_qualification.schema.json
- spec/contract/candidates/test_qualification_v1/tests/test_test_qualification_contract.py
- spec/contract/candidates/test_qualification_v1/fixtures/cases.json

Owned temporary files: `plans/contract_foundation/.checks/ct44-*` only.

## Verification

Check nonsymlink paths, exact whitelist, JSON/AST/local links and git diff --check. Use manual
Python -I -S -B and the existing admitted Darwin arm64 tools. Current and byte-identical
no-Git isolated tests/fixtures plus unchanged CT39/CT10 regressions are required. Cover service
and package positives; unknown-over-negative; source/configuration/environment/purpose binding;
license/security/limit refusals; no formal bootstrap; admission expiry/revocation; independent
operation authorization; pending cleanup and exact reconciliation; stale head/source/proof
rollback; replay/atomic failure/detached state; separate owner writes; explicit zero targets;
incomplete or failed exploratory evidence, mock/one-engine substitutions and non-grants.
Final independent security/reliability and semantic review must close on the combined candidate.

Final results: current and identical-byte no-Git isolated validation each passed **34 tests
and 34 fixture scenarios**. Unchanged CT39 **44** and CT10 **43** regressions passed.
All **429** exported runtime/input files matched the committed source before and after
execution; actual paths, the twelve-file whitelist, JSON/AST, local links and diff checks
passed. Final independent security/reliability and semantic reviews each report **0 Blocker /
0 Major / 0 Minor**. All findings are closed, all commands ended and owned temporary assets
were removed. Details are in [CT44 review](contract_foundation/CT44_REVIEW.md).

## Stop conditions and rollback

Stop affected work on authority/input/lock drift, unsatisfied platform prerequisites, conflicting
writers, invalid evidence, unresolved necessary findings or unverifiable current state. Update
the plan before material scope/input changes. Preserve reviewable diffs. Rollback uses a new
explicit commit or indexed slice, never reset or history rewrite.

## Deviations and remaining risks

No authority deviation. Owner authenticity, completeness, freshness, environment facts, enforceability,
review truth and physical cleanup are protected synthetic premises. Rejected transactions do
not persist newly supplied external knowledge; source owners must preserve complete current
cuts across failed attempts. Finite replay does not prove live enforcement, real independent
implementations, external currentness, physical cleanup or durable concurrent ownership.
Positive public qualification is unavailable under the accepted zero-target baseline.

F08.7 Formal admission and target set is next. It requires a separately indexed plan locking
accepted r27 member09 and ADR-BP02R3-003-R1 / ADR-BP02R3-004-R1, with the applicable BP05
freeze/Gate/evidence and BP03/BP04 boundaries. This slice contains no F08.7 implementation.
