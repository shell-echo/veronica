# CT03 surface tiers and Kernel admission boundaries

## Status and authorization

`accepted / surface-admission-slice-closed`. All three phases are complete; zero
remaining CT03 actions or review findings. The owner authorized implementation, checks,
independent review, corrections and local commits without routine confirmations.
No push, PR, installation, network experiment or external publication. Execution
baseline is locked in task context, not used as a semantic input in this plan.

## Scope

Deliver the static F00.2 Contract foundation as an unissued partial candidate.
Preserve all 55 BP00 concept-audit rows, all 34 Kernel Admission Matrix rows, and
all six Stability Tier rows, including every consumer, owner, compatibility,
versioning and promotion/demotion/removal qualification. Encode them as a bounded
JSON projection and check exact equality to the selected source tables, not a new
architecture registry or a hand-maintained summary of their meaning.

Provide closed fixture declarations for surfaces and their separate consumer,
ownership boundary, tier, version, validation, compatibility and migration bindings.
Pure checks cover exact consumption bindings, explicit shared-primitive mappings,
private-boundary exclusion, governed durable representation, and non-promotion by
storage, external test users, component tests or implementation success. Explicit
negative probes cover private Workflow identity substitution, Core facts supplied
only by telemetry, mandatory planning, and empty extension targets not erasing
Kernel portability. Outputs are fixture consistency only, never issued surfaces,
actual compatibility decisions, authentication, authorization or Gate outcomes.

## Non-goals

No changed Blueprint meaning, actual admission/promotion/demotion/removal decision,
public extension activation, production surface registry, real policy/evidence
resolver, lifecycle, compatibility window selection, data migration or Application.
Do not infer a total order of tiers or promote governance details into Kernel Core.
No complete Contract revision/manifest/conformance/Gate issuance. Existing accepted
r26, CT00/CT01/CT02 and tools remain read-only; no dependency or runtime acquisition.
Do not touch unrelated .f4-research-capture-parent. No repository-wide plan cleanup.

## Applicable authority and implementation inputs

Read root AGENTS.md, current STATUS/index, CT00 inventory F00.2 and encoding design,
and the closed CT02 plan/review for the existing tool boundary.

Sole architecture: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026,
Blueprint Digest sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2;
owner-selected authority veronica-repository-owner; record identity
 a8edc184-1235-4ca3-b0c8-d7db8e53f2ad; record Digest
sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3.

Exact sections: member 00 Project concept audit / Contract stability boundary /
Architectural invariants; member 01 Kernel Admission Matrix and Admission negative
fixtures; DECISIONS ADR-BP00-002-R2 and ADR-BP01-001-R1; member 11 Blueprint acceptance
versus platform maturity. Detailed lifecycle/decision owners remain with their later
source sections; BP00 demotion does not remove a downstream governed definition.

Read-only byte pins (SHA-256):

| Implementation/source input | SHA-256 |
|---|---|
| lineage_v1/run.py | 075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4 |
| lineage_v1/validate_lineage.py | f88989b2d9451f07f8df53ecd31c89afec1b417c6e743635afd82a8c947ee228 |
| r26/verify_revision.py | 9c7f4585ffe334e99bdf8aea0c2198588e41aeecf770b311951a7bbb80ea6745 |
| r26/00_ARCHITECTURE_BASELINE.md | 427332e6de52e58424020baa894c4d766fde088614e0b9d943a5d9fb9cac7cfc |
| r26/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md | 18caf78addca38f0acfe4d18a8024a64fa2a782c65e11007882202506277fe4e |
| r26/DECISIONS.md | 359441450dead9320e7aec1f857227b758208831b740ff09c763c9e76d5c8b91 |

CT02 transitively pins CT01 helper/schema and tools/contract/requirements.lock.
Reuse its exact CPython 3.13.16/Darwin arm64/eight-package environment and archive
integrity checks. Execute only already checked helper bytes. No fixture controls
source/module/tool paths. No stricter child AGENTS is present at dispatch.

## Mature mechanism comparison

Reuse admitted JSON Schema Draft 2020-12 and CT01 strict JSON/NFC/JCS mechanics.
Reuse CT02's reviewed stdlib bootstrap for full installed byte integrity and
isolated startup; do not duplicate archive/install/security implementations.
A policy engine or graph/database framework cannot decide the accepted source's
categories and adds no needed capability for this finite, read-only checker.
Custom code is confined to domain predicates and an exact table projection of
pinned known Markdown, not a general Markdown parser or authority resolver.

## Encoding and ownership boundary

The source catalog is complete row-level architecture data, with exact text/order;
it is not a type registry. Grouped audit labels stay grouped, so no substring/fuzzy
matching can create a normative identity. Every catalog field remains source-bound.

Surface declarations are synthetic fixture assertions. Each carries an ID, concept,
one tier, owner and ownership boundary, version, validation/compatibility/migration
labels, and explicit consumer IDs/boundaries. Labels express separate bindings, not
verified production policies. Every use or mapping resolves an exact known surface
and repeats its full binding; it cannot override those declarations. Adapter-private
use is restricted to its declared boundary and private observations. Shared code
requires explicit distinct surface mappings even when owners or policies are equal.
Every surface explicitly declares its concept and tier. Different surfaces of one
concept may have independent implementations or reuse only some primitives. The
fixture context records actual primitive reuse separately and may contain no such
mappings. A concept spanning tiers does not itself assert implementation sharing.
Reuse resolves an already declared primitive and compares its complete ordered
mapping list; a new name, subset, superset, reordered or substituted mapping does
not acquire declaration authority. Each fixture source key is checked against its
check/probe kind, not merely against the list of known source keys.

A durable-use check names a separate known persistent_internal representation with
migration/compatibility bindings; it does not change the original surface tier or
perform a migration. Private local storage lifecycle is outside that governed probe.
Promotion probes accept no authority decision: unchanged tier may be reported as
unchanged, while a requested new tier always requires separately authorized work.
Admission checks compare only the exact source category; no storage/test/visibility
observation may change it. No implicit positive Gate/grant is returned by any check.

## Ownership and exact write allowlist

One writer owns only:

- plans/CT03_SURFACE_AND_ADMISSION_BOUNDARIES.md (this plan).
- plans/contract_foundation/CT03_REVIEW.md.
- STATUS.md and plans/README.md current CT03 state, index and next entry.
- spec/contract/candidates/surface_v1/README.md and ENCODING.md.
- spec/contract/candidates/surface_v1/catalog.json.
- spec/contract/candidates/surface_v1/schemas/surface.schema.json.
- spec/contract/candidates/surface_v1/schemas/fixture.schema.json.
- spec/contract/candidates/surface_v1/fixtures/boundaries.json.
- spec/contract/candidates/surface_v1/run.py.
- spec/contract/candidates/surface_v1/validate_surface.py.
- spec/contract/candidates/surface_v1/tests/test_surface_contract.py.

Only exclusively created .checks/ct03-* children beneath plans/contract_foundation
may be used for exports and corruption tests, then removed. Unchanged CT01/CT02
regression suites may create their existing owned ct01-/ct02-* children there.
Existing tool runtime/artifacts are read-only. No new dependency or setup invocation.

## Phases and validation

1. Index this plan and verify accepted r26/exact reuse inputs before implementation.
2. Implement catalog, closed schemas, predicates, independent fixture expectations,
   tests and source-to-rule/fixture trace. No separate plan approval loop.
3. Validate, locally commit the exact candidate, obtain independent non-author
   review required by AGENTS, correct findings here, and close with local commits.

The supported new entry uses trusted /usr/bin/python3 -I -S -B in a cleared
environment. It verifies the pinned CT02 bootstrap, reuses its pre/post tool-tree
checks and runs the exact accepted r26 verifier before candidate execution. The
candidate runs under the verified interpreter with -I -S -B and explicit site path.

Checks: git diff --check, exact changed paths, UTF-8/LF/final LF/trailing whitespace/
local links; current and no-Git source export containing r26 and CT01/CT02/CT03 plus
tools source/lock (separate admitted tool root); full CT03 fixtures/unit tests and
unchanged CT01/CT02 regressions. Cover every table row, all six tiers/four categories,
wrong/missing/extra/duplicate fields, exact consumer/binding/version and source drift,
private sharing, explicit mappings, durable non-promotion, forbidden inferences,
unknown checker/reference, complete fixture enumeration, offline/no-effect behavior.

## Stop conditions

Input drift, an unsupported category/tier/owner meaning, a required new dependency,
need for real policy/authority/runtime side effects, path expansion, unresolved
required review or unverifiable state stops affected downstream work. Update this
plan before material scope/input/validation changes. Never repair upstream meaning
by adding a Contract enum or a fixture assertion.

## Rollback

Preserve existing work. Revert committed work only with a new explicit commit; do
not rewrite shared history or consumed r26/CT01/CT02. Remove only owned scratch.

## Validation record

Initial branch/HEAD/three-tree check and strict accepted r26 consumption passed.
Exact implementation/source pins match. Implementation is complete: current and
no-Git CT03 55 fixtures / 28 tests, CT01 78 / 32 and CT02 57 / 33 pass. The supported
launcher verifies strict accepted r26 in both locations. Owned scratch is removed.
Three initial independent review findings are closed; final independent security
and semantic exact-candidate re-reviews each report 0 blocker / 0 major / 0 minor.
The reviewed implementation is committed and unchanged by ProjectControl closeout.
Detailed results and limitations
are in [CT03_REVIEW.md](contract_foundation/CT03_REVIEW.md).

## Deviation

Review corrections remain within the same scope and write allowlist. The initial
cohort-wide shared-primitive requirement was stricter than the accepted source and
has been removed: independent implementations and partial reuse remain valid.
Declared reuse and fixture source traces are now enforced exactly. The plan was
updated before these corrections; consumed inputs and dependencies are unchanged.

## Remaining risk and subsequent work

Fixture declarations do not authenticate a production consumer/owner or prove real
compatibility, migrations, currentness, qualification, freeze or permission. Source
projection preserves obligations but does not execute their future lifecycle work.
Trusted host/OS/source and exclusive filesystem ownership remain preconditions;
pre/post integrity checks are not an adversarial filesystem sandbox. Existing flat
CBOR and publisher provenance limitations remain. Other F00 foundations, F01-F11,
full Contract conformance/Gate and Application remain beyond this static slice.

The next bounded entry is F00.4 fact ownership, one-way composition and observation
boundaries. First index its separate implementation plan against the CT00 inventory
and accepted r26 member 01, including the Audit/Recording owners and explicitly
referenced authority sections. F00.3's existing Blueprint integrity/acceptance
mechanism is reused unchanged; new full Contract package/acceptance work still
requires later domain closure. This next entry is not a new CT03 action.
