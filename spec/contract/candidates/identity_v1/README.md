# CT01 identity and reference candidate

**Unissued partial Contract candidate.** The local validator checks canonical
identity bytes, explicit fixture context and existing/planned reference separation.
It has no ContractRevision, ContractManifest, AcceptanceRecord, GateResult or
EvidenceBundle. Directory location and a passing test do not grant Contract authority.

## Exact accepted architecture

The sole architecture input is
[r26](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/README.md):

- BlueprintRevision: `veronica-blueprint-kernel-v1-revision-0026`.
- Blueprint Digest: `sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2`.
- Externally selected authority: `veronica-repository-owner`.
- AcceptanceRecord identity: `a8edc184-1235-4ca3-b0c8-d7db8e53f2ad`.
- Record Digest: `sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3`.

These are the repository owner's already selected trust inputs, not self-issued
acceptance. Use that package's verify_revision.py with --require-accepted and these
exact expected/trusted values before consuming it. Do not discover another package
through a latest alias, Git or a numeric revision. The full r26 remains canonical;
only its limited F00.1 subset below is encoded here. No upstream Digest is re-encoded.

## Surface, consumer and compatibility

Proposed surface `ct01.identity-reference`, tier `internal_governed`; sole present
consumer is this candidate's offline Contract validator/tests. Encoding versions are
listed in ENCODING.md. There is no issued internal Contract revision or deployed
consumer yet, no persisted platform data, Application API or public extension promise.
The candidate remains mutable during repository review. Before any real consumption,
a full Contract slice must issue its own immutable revision and explicitly govern
coordinated consumer migration, support and compatibility. It cannot silently treat
this candidate as an issued historical contract or rebind an issued identity.

The synthetic `fixture.note.v1`, `fixture.note`, `fixture.instance` and `fixture.owner`
values exist only in fixture inputs. They are not platform types, namespaces, owners
or registry registrations. The `s/o/x` vectors are codec examples only. Ordinary
instances require their explicit owning context, not public registration.

## Bidirectional source, rule and fixture trace

All source member names below are in the selected standalone r26 package. Fixture
`source` keys map to these rows; a key is traceability, never runtime authority.

| Source key and accepted source | Implemented field/rule | Fixtures and tests |
|---|---|---|
| `bp00.identity`: 00_ARCHITECTURE_BASELINE.md, Identity spaces / Common canonical rules; F00.1 | Ordered space/namespace_owner/local_identity, optional source-selected revision; UTF-8 NFC, case/no-trim, unambiguous length framing. identity schema, identity_parts/encode_identity/decode_identity. | identity encode/decode basic, revision, Unicode, partition, spaces, nonminimal/trailing/tag/type cases; independent CBOR length vectors and native guard tests. |
| `bp00.identity`: same source; 01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md, fact ownership / writer exclusions | Explicit fixture space, known owning context and arity; reject unknown owner/space; no identity reuse, including retired tuples. FixtureContext.admit/claim and context schema. | admit ordinary/versioned, unknown owner/space, wrong arity, claim reuse/retired/new; duplicate context tests. Context validation never issues an identity. |
| `bp00.references`: 00 Project concept audit FactVersionRef / PlannedTargetRef; 01 Kernel Admission Matrix, reference foundations | Closed existing/planned branches; exact typed identity/revision/content Digest and resolving fixture content vs expected absence. reference schema and FixtureContext.reference. | reference.json: exact/absent, version/identity/Digest mismatch, retired/existing planned target, missing/extra fields, unknown kind/type, wrong type-space and shape-only success. |
| `ct01.jcs`: 11_ARCHITECTURE_ACCEPTANCE.md, Blueprint acceptance versus platform maturity (Contract-owned encoding); CT00 ENCODING_AND_VALIDATION.md | Draft 2020-12 closed shapes, JCS payload bytes and strict transport; one explicitly synthetic typed digest resolver. note definition, parse_json/canonical_json/payload_digest. | canonical_payload.json, RFC 8785 Appendix B numeric vectors, UTF-16 sorting, duplicate JSON/invalid scalar/precision and typed set ordering. No generic GateSubject hash fallback. |
| `ct01.resources`: same Contract encoding permission and local tool admission | 64 KiB input and depth 32 resource bounds; fixed CBOR array/text preflight before mature decoder; exact built-in inputs before encoder. Bounds are operational, not identity semantics. | native guard mocks, oversize declared lengths, cyclic/deep inputs; rejected inputs cannot invoke native extensions. |
| `ct01.fixture-context`: 00 identity and reference distinction; 01 sole-writer exclusions | Finite explicit snapshot oracle, unique facts/retired claims, full fixture enumeration and source/check names. fixture schema and runner. | duplicate contexts/case IDs, unknown check, missing/extra fixture file and no-network tests. |

ADR-BP00-001-R2 owns product-scoped lineage; no lineage/actor/scope encoding is claimed
here. ADR-BP00-002-R2 owns the surface-tier boundary above. ADR-BP00-003-R2 and
004-R2 govern VCS-neutral identity/content and typed self-contained subject resolution;
this candidate preserves those boundaries but implements neither Blueprint packaging
nor any GateSubject branch. Equal content, paths, Git, observations or a borrowed
Digest never become an identity owner. Member 11 prevents encoding from inventing
missing authority, applicability or platform maturity.

## Files and execution

[ENCODING.md](ENCODING.md) defines exact bytes, fields, operational errors and exclusions.
The three schemas are immutable **within an exact reviewed candidate snapshot** and
resolve only through the explicit local registry; the URNs are unissued candidate
identifiers, not stable published schema URLs. No remote retrieval or format plugin.
All three fixture files must be present and every declared case must run; unknown
checks, duplicate IDs, malformed files and unexpected files fail closed.

Restore the admitted tool environment using
[tools/contract/README.md](../../../../tools/contract/README.md), then run the two
offline commands there. The self-test reports `bounded-artifact-validation-pass`
with `platform_gate: false`. Runtime errors do not disappear into a successful suite.
The unit suite includes independent known bytes, semantic negative cases, network
tripwires and setup archive-integrity cases. Temporary files remain task-local.

A no-Git export needs this candidate, the exact selected r26 package, tools/contract
source/lock, and the separately admitted Python environment. Source references and
all current meaning remain available without historical packages or Git objects.

## Deferred obligations and remaining risk

F00.1 lineage, scopes, actors, production namespace definitions and migration rules
are still unimplemented. So are F00.2/F00.3 and F01-F11 domain rules, full conformance,
Contract packaging/compatibility and ContractArtifactGate. A fixture snapshot does
not establish authentication, live currentness, CAS, trust, authorization, atomic
creation/non-reuse or production reference resolution. No service, credentials,
platform state change or extension compatibility promise is introduced.

Library provenance and mitigated native-parser risk remain as recorded in tool
admission. These Python tests and standard vectors are not independent cross-language
platform conformance. The next slice must preserve this limited status and lock its
own applicable upstream meanings before implementation.
