# CT03 surface and admission boundary candidate

Unissued static F00.2 Contract foundation. The candidate preserves source tables
and checks finite fixture declarations. It does not issue a surface, admission,
promotion, compatibility decision, authorization or platform Gate.

## Authority and input closure

Only [accepted r26](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/README.md)
supplies architecture meaning: Blueprint Digest
sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2.
Owner-selected external authority is veronica-repository-owner; record identity
is a8edc184-1235-4ca3-b0c8-d7db8e53f2ad; record Digest is
sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3.
These are existing owner selections, not trust issued by this checker.

run.py verifies the pinned existing r26 verifier and invokes strict accepted
consumption with those bindings before launching the candidate. The catalog then
compares all source table cells/row order to the exact selected member bytes.
Markdown cell delimiters/padding are omitted; cell text, grouped labels, all columns
and source order are preserved. No partial-text matching, abbreviation or alias
can become a normative identity. No earlier package or Git database is consulted.

| Read-only input | SHA-256 |
|---|---|
| lineage_v1/run.py | 075cb07ba7a0c36bc5437d3f1ea78e65485f3cc7717919242b18bf5b361673c4 |
| lineage_v1/validate_lineage.py | f88989b2d9451f07f8df53ecd31c89afec1b417c6e743635afd82a8c947ee228 |
| r26/verify_revision.py | 9c7f4585ffe334e99bdf8aea0c2198588e41aeecf770b311951a7bbb80ea6745 |
| r26/00_ARCHITECTURE_BASELINE.md | 427332e6de52e58424020baa894c4d766fde088614e0b9d943a5d9fb9cac7cfc |
| r26/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md | 18caf78addca38f0acfe4d18a8024a64fa2a782c65e11007882202506277fe4e |
| r26/DECISIONS.md | 359441450dead9320e7aec1f857227b758208831b740ff09c763c9e76d5c8b91 |

[CT02](../lineage_v1/README.md) transitively pins the CT01 helper/schema and exact
tool lock. Its original integrity checker compares the entire extracted runtime
and installed site-packages to nine pinned cached archives before and after each
run. CT03 reuses that checked code, with isolated -I -S -B startup, an explicit
verified site path and a minimal child environment. No .pth, cwd/PYTHONPATH search,
new package, network, installation, extraction or tool mutation is involved.
Only verified helper bytes are executed; no fixture can select a module or path.

## Emitted surface and encoding

Proposed surface ct03.surface-admission-foundation, proposed tier internal_governed,
consumed only by these offline Contract validators. Encoding versions are
ct03-source-tables-v1 (the catalog) and ct03-fixtures-v1 (the fixture envelope).
No immutable production contract/schema revision, public API or compatibility
window is issued. JSON object order is transport-only; source row sequence matters.
No new payload Digest or canonical package codec is introduced.

Surface/consumer/primitive IDs, version and policy labels are synthetic fixture
labels. The context asserts them separately; it does not authenticate an owner or
prove the referenced policy. A complete binding means owner, ownership boundary,
tier, concept, version, validation, compatibility and migration are kept distinct.
Even identical policy labels cannot collapse distinct surface identities. All six
tiers are exercised as fixtures; none is activated by a passing test. Surfaces of
one concept may use independent implementations or partial primitive sharing.
Only declared reuse is checked; an input cannot invent or change that declaration.
Every fixture source key is bound to its specific checker/probe kind.

## Source, checker and fixture trace

| Exact r26 source | Preserved boundary | Machine coverage |
|---|---|---|
| Member 00 Project concept audit, all 55 rows and five outcome definitions | retain/merge/demote/rename/remove and every disposition; grouped labels stay grouped | catalog audit projection; all rows/all wrong outcomes in unit tests; audit-* cases |
| Member 01 Kernel Admission Matrix, all 34 rows and four category definitions | mutually exclusive category; all consumer/authority/rationale/demotion/open-evidence columns preserved | catalog admission projection; every row against all categories; category-* cases |
| ADR-BP00-002-R2 Decision tier table, all six rows | exact consumer/authority/compatibility/versioning/evolution commitments; no tier order | catalog tiers projection; six declarations, all binding substitutions and all tier transitions |
| ADR-BP00-002-R2 explicit mapping paragraph; member 00 Contract stability boundary | each reused surface retains identity, authority, validation, version, compatibility and migration | exact declared primitive and ordered mappings; independent/partial reuse positives; unknown/subset/superset/reordered/substituted mapping negatives; private reuse stays local |
| ADR-BP00-002-R2 adapter_private row and final fixture | private surface is consumed only within its declared ownership boundary, never as a platform fact | private use, cross-component, private-as-platform-fact cases; constructor rejects external private consumer |
| ADR-BP00-002-R2 persistent_internal row and first fixture | durable use requires explicit persistence governance and no public promotion | internal-persisted-without-public-promotion, missing/wrong representation and concept mismatch tests |
| ADR-BP00-002-R2 experimental/public rows and second/third fixtures; member 01 last admission fixture | external users, component tests, storage and implementation success do not promote a tier/category or create a Gate | promotion probes across all tiers/observations; source category comparisons remain unchanged |
| Member 01 Admission negative fixtures; ADR-BP01-001-R1 | Workflow ID cannot replace WorkOrder/AgentRun; Core facts cannot be satisfied by telemetry; zero public targets keep Kernel portability | workflow-not-*; telemetry-is-not-core-fact; empty-targets-preserve-kernel-portability |
| Member 01 optional-plan admission row; member 00 AgentStep audit row | plans are optional governance candidates, not mandatory Core execution facts | plan-not-required-for-every-runtime; literal optional-plan category test |
| Member 11 Blueprint acceptance versus platform maturity | Contract chooses encoding only; no new writer/authority/maturity | closed Schema, fixed source/reuse pins, non-grant output flags; no actual decisions or effects |

The table projection preserves complete text but does not execute real lifecycle
obligations. Before any actual surface issuance, its owning slice must resolve and
prove the following under accepted authority:

| Tier | Runtime/authority work not established by this static candidate |
|---|---|
| application_facing_stable | exact ClientApplication contract, support window/errors, accepted promotion and supported deprecation/migration |
| public_extension_stable | exact activated Port/Profile, qualification/replacement evidence, freeze/support and governed retirement |
| internal_governed | actual declared consumer inventory, coordinated compatibility and migration of every consumer/persisted dependency |
| persistent_internal | deterministic migration, recovery/rollback, mixed-version policy and actual reader/data convergence |
| experimental | real opted-in bounded consumers, policy, expiry, rollback and no stranded authoritative state |
| adapter_private | actual ownership isolation and private-state cleanup; a new governed surface before cross-boundary consumption |

BP00 audit demotion does not erase detailed downstream accepted definitions; it
prevents automatic Core admission. Source table rows are not independently minted
platform facts. [ENCODING.md](ENCODING.md) describes the bounded fixture API and errors.

## Run and relocate

From repository root with the already admitted tools/cache present:

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/surface_v1/run.py fixtures
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/surface_v1/run.py tests
```

All 55 fixtures and 28 unit tests must run. Results explicitly keep platform_gate,
surface_issued and operation_authorized false. Missing/unknown cases/files/checks,
source/tool byte drift or failed accepted r26 consumption stop the run.

A no-Git export includes all three candidate directories, the complete selected r26
package and tools/contract source/lock. Use --tool-root /absolute/path/to/tools/contract
before fixtures or tests to point to the separately admitted tool tree/cache. Both
source and tool locks must remain exact. CT01/CT02 regressions retain their original
CT02 isolated run.py modes. No Git object, sibling revision or binary source commit
is needed; this slice does not install tools for a different platform.

## Remaining risk

The host Python/OS and reviewed source must already be trusted. Pre/post byte
checks detect ordinary drift; exclusive filesystem ownership remains a precondition
because checks cannot defeat malicious concurrent replacement. CT01's guarded flat
CBOR and publisher-provenance limits remain. Fixture identity/consumer declarations
are not authenticated, current production facts. Complete F00 composition, F01-F11,
Contract conformance/compatibility/Gate and Application remain later work.
