# BP00 Decision Revisions

This file contains independent ADR Decision Revisions for the BP00 Candidate. Each canonical ADR payload includes its own authority-issued identity and is hashed independently from the enclosing BlueprintRevision.

## ADR Digest declarations

| Decision Revision identity | Canonicalization | Declared Digest |
|---|---|---|
| `ADR-BP00-001-R1` | `veronica-adr-c14n-v1` | `sha256:d5ef92acb654b42ab75cda6089b62272d7fb1e35a26c6a5f3685e3cd5e314d9a` |
| `ADR-BP00-002-R1` | `veronica-adr-c14n-v1` | `sha256:46a8312c38cd4c05ad3b51b74cf8cb717779db9aaed6425afda9ee0688d8f6f7` |
| `ADR-BP00-003-R1` | `veronica-adr-c14n-v1` | `sha256:e152694f48c78d2efcb13f82b78ef3841dad07d46186741069f6b892810f78ed` |
| `ADR-BP00-004-R1` | `veronica-adr-c14n-v1` | `sha256:dfcca232b4544d319dd64f9a1969c42a3ff701d75ba2c2ae2d66c6270a122259` |
| `ADR-BP00-005-R1` | `veronica-adr-c14n-v1` | `sha256:6c888b37bc46a0d603f687d35acdb12dda5ed7077e60b94dc0a9ccdacd2c381b` |

`veronica-adr-c14n-v1` takes the exact UTF-8/LF bytes strictly between a matching `ADR-CANONICAL-START` and `ADR-CANONICAL-END` marker. Markers and this declaration table are excluded. The payload must end with exactly one LF. Prefix the payload with the exact ASCII bytes `veronica-adr-c14n-v1`, one NUL, its base-10 payload byte length without leading zeroes, and one NUL; SHA-256 hashes that stream. Because the Decision Revision identity appears inside the payload and the Digest declaration does not, identity is bound and self-reference is avoided.

From an export root, this command prints all recomputed ADR Digests without Git:

```sh
extract_adr() {
  LC_ALL=C awk -v start="<!-- ADR-CANONICAL-START:$adr -->" -v end="<!-- ADR-CANONICAL-END:$adr -->" '
    $0 == start { if (inside || found) exit 2; inside=1; found=1; next }
    $0 == end { if (!inside) exit 3; inside=0; closed=1; next }
    inside { print }
    END { if (!found || !closed || inside) exit 4 }
  ' spec/blueprint/DECISIONS.md
}
for adr in ADR-BP00-001-R1 ADR-BP00-002-R1 ADR-BP00-003-R1 ADR-BP00-004-R1 ADR-BP00-005-R1; do
  bytes=$(extract_adr | LC_ALL=C wc -c | tr -d '[:space:]')
  digest=$(
    (
      printf 'veronica-adr-c14n-v1\0%s\0' "$bytes"
      extract_adr
    ) | openssl dgst -sha256 | awk '{print $NF}'
  )
  printf '%s sha256:%s\n' "$adr" "$digest"
done
```

The declarations are consistency values, not authenticity or acceptance proof.

<!-- ADR-CANONICAL-START:ADR-BP00-001-R1 -->
## ADR-BP00-001: Product-scoped Tenant lineage

- Decision Revision identity: `ADR-BP00-001-R1`
- Status: Candidate
- Owner: BP00 architecture authority

### Context

Business identity and Veronica isolation are different authorities. One BusinessApplication may expose multiple products or registered entry points. Treating a business organization or user as a globally shared Veronica Tenant would make product policy, data, capability, quota, and migration boundaries depend on external equivalence that Veronica does not own.

The evaluated alternatives were:

1. one global Tenant per external organization across all BusinessApplications and products;
2. one Tenant per BusinessApplication with multiple ClientApplications sharing it;
3. one product-scoped Tenant projection under exactly one ClientApplication.

The first two alternatives create implicit cross-product visibility and make revocation, deletion, data residency, and capability policy ambiguous. They also require Veronica to decide external organization equivalence.

### Decision

Select product-scoped lineage:

```text
BusinessApplication -> ClientApplication -> Tenant -> Principal
```

- A ClientApplication is Veronica's registered product/entry projection and binds to exactly one BusinessApplication projection.
- A Tenant binds to exactly one ClientApplication and cannot move, merge, or share authority across ClientApplications.
- A Principal binds to exactly one Tenant.
- The same external organization, service, or person in another ClientApplication is represented by a different Tenant or Principal projection.
- Cross-product cooperation requires an explicit, authorized exchange using separately governed identities and data policy. Shared external identifiers or equal display labels never create lineage equality.
- CapabilityScopeRef narrowing must remain within this lineage. Cache keys, search indexes, object paths, queues, recordings, telemetry projections, and operational access must preserve it even when their physical infrastructure is shared.

### Consequences

- Isolation, policy, quota, retention, and deletion can be reasoned about at a product boundary.
- BusinessApplications may maintain their own cross-product relationship, but Veronica stores only governed local projections or exchange decisions.
- Moving data or capability configuration across products is migration/import work, not an in-place Tenant reassignment.
- Deduplication by external identity may optimize storage only if it cannot widen visibility, authority, retention, or deletion scope.

### Fixtures

| Case | Required result |
|---|---|
| Same external organization appears in ClientApplication A and B | Create or resolve separate Tenant projections. |
| Principal under Tenant A addresses Workspace or capability under Tenant B | Reject as cross-lineage. |
| Service principal for ClientApplication A supplies a Tenant from A | Identity alone is insufficient; require an explicit operation authority. |
| Service principal for ClientApplication A supplies a Tenant from B | Reject before policy evaluation. |
| Migration imports selected content from A to B | Produce a new B-owned fact with source provenance and authorization; do not reparent the A fact. |
<!-- ADR-CANONICAL-END:ADR-BP00-001-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP00-002-R1 -->
## ADR-BP00-002: Contract Stability Surface and Tier model

- Decision Revision identity: `ADR-BP00-002-R1`
- Status: Candidate
- Owner: BP00 architecture authority

### Context

Project-level vocabulary previously mixed public Application APIs, possible extension points, internal cross-component messages, stored representations, experiments, and Adapter-private objects. Code reuse or schema persistence does not make these surfaces carry the same compatibility promise. Kernel admission, Port/Profile classification, and maturity are separate decisions.

### Decision

Adopt six named Contract Stability Tiers. Tier identifiers are categories, not a total maturity order.

| Tier | Consumer | Authority owner | Compatibility and migration commitment | Versioning | Promotion, demotion, and removal |
|---|---|---|---|---|---|
| `application_facing_stable` | BusinessApplication through an exact ClientApplication contract | accepted Blueprint owns meaning; Contract owns encoding | documented backward-compatibility window, explicit errors, and migration/deprecation path | immutable Contract revision identity plus surface version | promotion requires accepted meaning, consumer fixtures, and compatibility review; breaking demotion/removal requires a new revision, supported migration, and expiry of the stated window |
| `public_extension_stable` | independently implemented extensions for an exact Port/Profile | accepted Blueprint/Contract and later Kernel freeze authority | compatibility only for the exact activated Port/Profile and support policy; replacement/conformance evidence is mandatory | immutable Port revision and Profile identity/Digest | only an exact qualified candidate may be activated; no in-place demotion; retirement uses a new revision, support policy, migration, and governed removal |
| `internal_governed` | separately deployable or separately owned Veronica components | owning Blueprint context and Contract slice | coordinated compatibility across declared consumers; no third-party promise | immutable internal contract revision | promotion requires consumer inventory and public-surface review; demotion/removal requires all consumers migrated and evidence that no persisted dependency remains |
| `persistent_internal` | current and future Application code reading durable internal data | fact-owning Blueprint context and persistence Contract | deterministic migration, rollback/recovery, and mixed-version policy; no public API promise | immutable schema/state-format revision | promotion is independent of persistence; demotion/removal requires completed data migration or governed deletion and no reader on the old format |
| `experimental` | explicitly opted-in, bounded consumers | named experiment owner under accepted policy | no stable compatibility promise; data, authority, and rollback boundaries still apply | experiment revision and expiry | promotion requires a new reviewed stable surface and migration plan; expiry/removal follows declared experiment policy and cannot strand authoritative state |
| `adapter_private` | one Adapter/implementation ownership boundary | Adapter owner | no cross-component or public compatibility promise | private implementation version if needed | cannot be consumed as platform fact; sharing promotes it to a governed tier first; removal is local after private state cleanup |

The same normative concept may not silently occupy multiple Tiers. An implementation primitive may be reused only through explicit mappings that preserve each surface's identity, authority, validation, compatibility, and migration rules.

A Tier does not grant Kernel admission, discovery, resolution, dispatch, applicability, Gate success, or maturity. A database schema may be `persistent_internal` but not public. A Kernel Core concept may have only internal consumers. An experimental public-looking endpoint remains experimental until a new accepted decision promotes it.

### Rejected alternatives

- A single `public/internal/private` flag is too coarse for extension compatibility and persistent migration.
- Deriving stability from file location, exported code visibility, API transport, or database persistence confuses implementation with commitment.
- Treating Tier as a maturity ladder lets testing or installation silently promote compatibility.

### Fixtures

| Case | Required result |
|---|---|
| Internal type is serialized into a durable store | It requires persistent migration governance but gains no public promise. |
| Experimental endpoint has external test users | It remains experimental until a new accepted promotion decision. |
| Public extension implementation passes one component test | No promotion; exact qualification and freeze inputs remain required. |
| Application and extension surfaces reuse one schema primitive | Maintain separate surface identities and compatibility decisions. |
| Adapter-private RuntimeSession is referenced by another component | Reject or promote through a new governed surface before consumption. |
<!-- ADR-CANONICAL-END:ADR-BP00-002-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP00-003-R1 -->
## ADR-BP00-003: VCS-neutral BlueprintRevision and ADR Decision Revision identity

- Decision Revision identity: `ADR-BP00-003-R1`
- Status: Candidate
- Owner: BP00 architecture authority

### Context

Git identifies repository history, not Veronica content. A consumer must identify and verify architecture from a self-contained export with no `.git` directory. Both a BlueprintRevision and each ADR Decision Revision need stable identity, deterministic canonical bytes, a Digest binding, and an explicit self-reference strategy.

### Decision

Use authority-issued, non-content-addressed revision identities that are cryptographically bound to canonical content Digests.

For the BP00 Candidate:

- BlueprintRevision identity is `veronica-blueprint-kernel-v1-candidate-0001`.
- Canonical members, in order, are `spec/blueprint/00_ARCHITECTURE_BASELINE.md`, `spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md`, `spec/blueprint/DECISIONS.md`, and `spec/blueprint/README.md`.
- `spec/blueprint/AGENTS.md`, Git data, repository plans/status, translations, timestamps outside members, and undeclared files are non-members.
- `veronica-blueprint-c14n-v1` uses the exact member bytes except that the README's one `lifecycle` line and one self-referential `declared_digest` line are replaced by fixed sentinels. It binds the Revision identity, metadata/canonicalization versions, algorithm, member declaration, member paths, byte lengths, and canonical member bytes.
- UTF-8 without BOM, LF, exactly one final LF, fixed member order, explicit NUL separators, base-10 byte lengths, SHA-256, and lowercase hexadecimal are mandatory.
- `lifecycle` is non-canonical process metadata. Acceptance does not mutate canonical bytes or imply a new identity; an authorized acceptance record must refer to the exact identity/Digest pair.
- Any canonical content change creates a new BlueprintRevision identity. An identity is never rebound.

Each ADR uses `veronica-adr-c14n-v1` and a canonical payload delimited by exact identity-bearing markers in this file. The marker and Digest declaration are excluded. The stream binds the canonicalization identifier, byte length, and exact payload bytes. The payload itself contains the Decision Revision identity. Any normative decision change creates a new Decision Revision identity and block; an old block is not rewritten after acceptance.

ADR Decision Revision blocks are canonical members of the enclosing Blueprint through `DECISIONS.md`. Their independent declared Digests are outside their own payloads but inside the Blueprint member. Therefore:

1. ADR self-reference is avoided because an ADR does not hash its declaration.
2. Blueprint self-reference is avoided because the README canonical representation replaces the declared Digest with a fixed sentinel.
3. Blueprint identity and member declaration are bound because the remainder of README is canonical content.
4. Blueprint Digest covers the ADR declarations, block order, and payload bytes.

The in-package declared values prove consistency only. Authenticity, official acceptance, Release Authority, and supply-chain trust require a separately governed package-external trust input such as a trusted expected Digest, signature, or attestation. BP00 does not select that mechanism.

### Required fixtures

| Fixture | Required result |
|---|---|
| Recompute every ADR twice | Each pair is equal and matches its declaration. |
| Change one canonical ADR payload byte while keeping its declaration | ADR mismatch; enclosing Blueprint mismatch. |
| Change only an ADR Digest declaration | ADR recomputation no longer matches the declaration; enclosing Blueprint also changes. |
| Recompute Blueprint twice | Both values equal the declared Blueprint Digest. |
| Change one canonical member byte | Blueprint mismatch. |
| Change Blueprint revision identity but keep the old declaration | Blueprint mismatch because identity is in the canonical metadata prefix. |
| Add, modify, and remove a declared synthetic non-member | Blueprint Digest remains unchanged. |
| Copy only self-contained metadata and members to a directory with no Git data | All identities resolve and all Digests recompute. |
| Change optional Git provenance/location metadata | No identity, Digest, resolution, or applicability result changes. |

### Consequences

- Repository-relative member paths are canonical package keys, not Git locations. An export preserves them as package structure.
- A machine-readable manifest is unnecessary for this revision; future replacement requires a new canonicalization/metadata version and revision.
- SHA-256 collision resistance is an integrity assumption, not a signature or source-authentication mechanism.
<!-- ADR-CANONICAL-END:ADR-BP00-003-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP00-004-R1 -->
## ADR-BP00-004: VCS-neutral and self-contained GateSubject boundary

- Decision Revision identity: `ADR-BP00-004-R1`
- Status: Candidate
- Owner: BP00 architecture authority

### Context

Future Gates validate different subject kinds. Git commits, branches, tags, repository paths, or worktrees may locate repository history but disappear from exported artifacts and cannot identify an Application, Blueprint, Contract, Module package, environment, or other governed subject. Subject identity and Gate applicability are also different questions.

### Decision

Every future GateSubject is VCS-neutral and self-contained.

A subject-owned package must provide:

- an exact subject kind from a closed accepted union;
- its subject-owned immutable identity or revision identity;
- the applicable subject-owned canonical, content, artifact, or package Digest and algorithm;
- self-contained metadata sufficient to locate and resolve the declared content inside the subject package;
- canonicalization/version metadata needed to recompute integrity;
- any VCS-neutral subject metadata required by an accepted applicability predicate.

The final `GateSubjectRef` union, branch-specific fields, and Contract schema are not defined by BP00. Future accepted Blueprint and Contract must define them without reintroducing Git as a required field or creating a repository-artifact fallback branch.

Subject processing is ordered:

1. parse the accepted subject kind and subject-owned metadata;
2. resolve the subject-owned identity from the package;
3. recompute and match its declared Digest using the subject's canonical rules;
4. resolve the exact subject content/artifact/package;
5. load the exact GateDefinitionRevision and accepted applicability predicate;
6. evaluate applicability using VCS-neutral subject metadata plus the required typed inputs;
7. resolve every applicable typed input before Gate execution.

Identity/Digest alone never decides applicability. The subject cannot self-declare an obligation inapplicable. Missing kind, identity, Digest, member, mapping, typed input, or predicate result fails closed.

Git commit, branch, tag, repository path, working-tree location, build host, or repository remote may be recorded outside the canonical subject as optional provenance/location metadata. Adding, deleting, or changing it cannot change subject identity, Digest, resolution, or applicability.

### Fixtures

| Case | Required result |
|---|---|
| Subject package verifies in a directory with no `.git` | Resolve identity/content and continue to applicability. |
| Git commit changes while subject package bytes and metadata do not | Subject identity/Digest/applicability inputs are unchanged. |
| Subject Digest matches but applicability mapping is absent | Block; do not infer not-applicable. |
| Subject claims `not_applicable` but accepted mapping says applicable | Ignore the claim and require typed inputs. |
| Subject kind is unknown or resolves to the wrong Digest type | Reject before Gate execution. |
| Repository path exists but subject-owned package identity is missing | Reject; location is not identity. |

### Consequences

- Repository provenance remains useful for diagnosis but cannot be the only current meaning.
- Gate Evidence can travel with exported artifacts without Git.
- Future Gate and Evidence schemas must keep applicability, integrity, authenticity, and maturity as separate decisions.
<!-- ADR-CANONICAL-END:ADR-BP00-004-R1 -->

<!-- ADR-CANONICAL-START:ADR-BP00-005-R1 -->
## ADR-BP00-005: One-way Technology Feasibility Track

- Decision Revision identity: `ADR-BP00-005-R1`
- Status: Candidate
- Owner: BP00 architecture authority

### Context

Architecture must be technically feasible, but implementation experiments can gain accidental authority if they select architecture by momentum. BP04 owns reliability and operability assumptions. BP05 needs current feasibility information before it closes Witness and freeze obligations. No executable feasibility task exists in BP00.

### Decision

Use this one-way responsibility chain:

```text
BP04 accepted hypothesis and candidate technology decision
  -> separately indexed future TF00 feasibility execution and report
  -> BP05 coverage check and veto handling
```

BP04 must define, for every hypothesis assigned to the track:

- exact hypothesis identity and owning ADR Decision Revision;
- comparison basis and bounded candidate set, if any;
- required environment and observations;
- success, failure, inconclusive, and veto conditions;
- safety, reversibility, cleanup, cost, and stop boundaries;
- which Blueprint owner must act if the hypothesis is vetoed.

Future TF00 may only execute a separately indexed, bounded, reversible plan after BP04 is accepted. Its report is non-authoritative feasibility input. A result may support a candidate, be inconclusive, or demonstrate infeasibility and veto the candidate. TF00 does not:

- create or modify Blueprint/ADR or Contract facts;
- become Application code or a dependency lock;
- produce a platform GateResult, EvidenceBundle, or maturity result;
- select a technology or compatibility promise merely because a prototype works;
- redefine hypothesis criteria after observing a preferred result.

BP05 must map each applicable BP04 hypothesis to exactly one current report. Missing, stale, scope-mismatched, or inconclusive input blocks only the affected BP05 conclusion unless the accepted applicability mapping requires broader blocking. A veto blocks BP05 and CT00 until the exact upstream Blueprint/ADR owner issues a new revision or explicitly removes the hypothesis through an authorized revision. BP05 cannot repair the architecture itself.

### Fixtures

| Case | Required result |
|---|---|
| TF00 prototype succeeds under narrower conditions than the hypothesis | Report the limitation; do not mark the hypothesis satisfied. |
| TF00 shows the candidate violates a veto condition | Veto and return to the named upstream owner. |
| BP05 has no report for an applicable hypothesis | Stop the affected closure and CT00. |
| TF00 report contains a framework selection not authorized by BP04 | Treat selection as non-authoritative observation only. |
| Repository review accepts the TF00 plan/report | No platform Gate, Evidence, Application, or maturity is created. |

### Consequences

- Architecture retains authority while still allowing empirical veto.
- Feasibility work cannot start in BP00 and cannot be hidden inside BP05.
- Vendor-neutral observability feasibility remains a BP04 hypothesis responsibility even if no PublicExtensionPort target is selected.
<!-- ADR-CANONICAL-END:ADR-BP00-005-R1 -->
