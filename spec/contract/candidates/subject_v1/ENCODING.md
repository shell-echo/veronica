# CT49 finite typed subject encoding

## Scope and authority

Accepted r27 member11 and ADR-BP00-004-R2 / ADR-BP05-002-R1 authorize exactly nine
GateSubject branches. Member09 supplies the explicit initial zero public-target
set; member12 excludes future results/freeze decisions from Kernel subject bytes;
member10 requires exact deployment bindings for Evaluation. The byte-checked catalog
projects these sources, not a new authority. The admitted strict JSON/JCS primitive
is reused through pinned CT07/CT01 code; no new generic serializer is implemented.

This is content resolution for finite synthetic fixtures, not a published complete
Contract or a Gate implementation. Root-bound source snapshots are protected premises,
not authentic owner services or a way to infer applicability from a Digest. Member
files are opaque exact bytes: this resolver does not establish that a declared schema,
fixture or conformance member is parseable or valid in its eventual format. Those
checks belong to the later ContractArtifactGate and its locked encoding rules.

## Canonical document and reference

Every subject document contains exactly `encoding`, `branch`, `identity`, `content`.
Encoding is `veronica-ct49-subject-jcs-v1`; identity contains owner/id/revision. Each
branch fixes its named owner and its own closed content schema before serialization.
The reference contains branch/owner/id/revision and `sha256:` of the complete RFC8785
canonical document bytes. The branch and identity are inside those bytes: another
branch's Digest is never borrowed, and an unknown branch never reaches hashing.
The public `canonical_subject`, `subject_ref` and `make_subject` entry points all
perform this typed check. Generic byte hashing is used only for declared content
files, never as a fallback subject resolver.

Canonical bytes are required on disk, without a BOM, duplicate keys, trailing newline,
whitespace alternatives, floats, coerced booleans or implicit `current`/`latest` IDs.
Identity strings are NFC and case-sensitive without normalization. Closed schemas
reject Git identity/provenance, EnvironmentRevision as a subject, alternate fields,
future results and subject-owned applicability assertions. Reference revision is a
bounded positive decimal string; the finite transport/frame limits are operational
constraints, not a universal domain identity policy.

## Branch content and composition

| Branch | Verified content bindings |
|---|---|
| ContractRevision | Exact accepted Blueprint/trusted tuple and all 56 effective ADR identities/Digests; at least one schema, fixture and conformance file, plus encoding/compatibility revisions. File integrity is not semantic conformance or Contract issuance. |
| ApplicationDependencyLockRevision | Exact Contract, platform/toolchain and ordered dependency graph. Every source/package/image/dependency entry has immutable identity/revision/Digest, exact artifact bytes, explicit dependency edges, license/security/integrity/upgrade/exit references. Every edge resolves without cycles. |
| ApplicationBaselineRevision | Exact Contract and matching lock, implementation/build bytes, complete declared component/artifact/interface closure and operating profiles. |
| PlatformIntegrationRevision | Exact baseline, the same complete components/interfaces, composition/configuration and state/migration compatibility references. |
| ExtensionQualificationSubjectRevision | Exact Contract and accepted r27 zero-member declaration, with zero qualified candidates. Schema records complete target Port/Profile/Contract/pair/admission/environment/Witness fields, but a nonempty target set is unsupported until a new accepted BP02 revision. |
| KernelBaselineRevision | Same Blueprint/Contract/lock/baseline/integration/extension composition; declaration and candidates match the extension subject. Support/upgrade/retirement, Witness/applicability, reliability/security/data/authorization/compatibility inputs and runtime/environment classes remain explicit. No future freeze/result field. |
| ModulePackageRevision | Exact Kernel and its Contract, externally owned freeze reference, definition/package bytes, acyclic Module package dependency closure on the same Kernel/Contract, support and explicit test/formal scope. At least one scope is present; public Profile targets remain zero. |
| DeploymentRevision | Exact Kernel and its Application baseline, external freeze, EnvironmentRevision, explicit complete formal activation projection, workload/scope/configuration/resources/failure domains/rollback/operations. |
| EvaluationSubjectRevision | Exact deployment and matching environment/formal activation projection, frozen profile/data/fixture/evaluator/model/prompt and nonempty ordered execution coverage. It does not recompute CT48 assessment or issue an EvaluationDecision. |

All sequence/set ordering is ascending JCS bytes of each row, with no duplicate rows;
shared references must have exactly one Digest. Components and dependencies additionally
have unique reference identities. No sorting, implicit defaults or missing-members-as-zero
repair occurs in the resolver. The initial target declaration matches the byte-verified
accepted r27 member09 choice, rather than an empty filesystem query. Zero targets remove
only extension member rows, never Kernel obligations or applicability requirements.

The finite baseline requires at least one component/interface and operating profile;
lock/dependency/package/file lists are bounded. These are supported fixture encodings,
not claims that all future valid implementations have the same topology. Changing
this supported encoding or accepting new public targets needs a separately reviewed
input/encoding revision, not an ad hoc extra field.

## Package and filesystem closure

`index.json` is canonical JSON with exactly `format: ct49-package-v1`, root reference,
and the ordered complete reachable subject-reference list. Every subject file is
`subjects/<branch>/<digest-hex>.json`. Each role-specific member descriptor contains
exact role/path/Digest/byte length and locates `members/<role>/<digest-hex>.bin`.
The index, every referenced subject and every declared member must resolve. Missing,
extra/unreachable subjects, extra files/directories, alternate paths, wrong hashes or
lengths and cross-subject composition mismatch reject. Shared identical member bytes
may be referenced repeatedly by different documents; each declared collection remains
unique. No selected dependency is fetched from the network or outside this package.

An optional regular `provenance.json` file is outside canonical content and is never
parsed, executed or used for currentness/applicability. Adding, removing or changing
it between resolutions cannot affect subject identity or the resolution result.
A surrounding repository and its `.git` database are irrelevant; the subject package
itself has an exact layout, with no `.git` content branch or resolver.

The absolute package path is opened from the filesystem root one component at a time
with `O_DIRECTORY|O_NOFOLLOW`. A pinned directory descriptor anchors subsequent opens.
Streaming directory iteration rejects symlinks/special files/hard links and checks
at most 512 entries, depth 5, 1 MiB per member and 8 MiB total before accepting a
snapshot. JSON documents retain the admitted 65,536-byte/depth limits. Reads are
bounded; file identity/type/metadata are checked around reads, the complete tree is
rescanned, and the root path is reopened without symlinks to verify its inode has not
been replaced. These checks return a bounded verified snapshot, not immutable storage
or immunity to privileged filesystem interference. Future consumers must re-resolve.

## Protected inputs and applicability boundary

Only after typed canonical bytes, member closure and composition pass does `resolve`
check `ct49-protected-cut-v1`: the exact root, complete subject current-head rows and
complete source-reference rows. Each row has exact reference and current/revoked/unknown
disposition. Missing/extra rows, duplicate logical heads, wrong revisions/Digests,
revoked or unknown inputs reject. The snapshot binds the entire root content, including
source projections and their relationships; it is explicitly supplied trusted fixture
input, not a self-certified file in the subject package.

Opaque source references do not pretend to resolve F10.2 environment or F10.4 evidence
bytes. Their authentic current content, declared closure and semantic relationships
remain protected owner premises: for example actual supply-chain approvals, freeze
bound to Kernel, formal activation membership, profile/data/evaluator/coverage
correspondence and physical handling permissions. A synthetic snapshot cannot prove
those premises. Concrete authenticated adapters and detailed upstream composition
must be implemented before real Gate execution. Inaccessible required real source
proof cannot be replaced by this test cut or a matching hash.

Resolution returns the exact subject reference, closure counts, `content_resolved`,
`protected_current_cut`, and `applicability: unresolved`. Every flag in `NO_GRANTS`
is false, including source authentication, Gate execution/pass, issuance, freeze,
activation, readiness, production, operation and export. No GateDefinition or accepted
applicability mapping is implemented here, so even intact bytes and a complete test
cut do not grant an exemption or permit a Gate run. F10.2-F10.4 and full Contract/
Application remain later slices.
