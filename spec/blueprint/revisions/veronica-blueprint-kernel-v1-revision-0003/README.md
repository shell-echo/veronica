# Veronica Blueprint Revision

This directory is the explicit, Candidate-only package for the BP00 revision `veronica-blueprint-kernel-v1-revision-0003`. It is not an accepted Blueprint and contains no AcceptanceRecord. The existing `veronica-blueprint-kernel-v1-revision-0002` package remains immutable and independently verifiable at `spec/blueprint/`.

## Reading order

1. Verify and read the explicit [base package entry](../../README.md).
2. [Architecture baseline delta](00_ARCHITECTURE_BASELINE.md)
3. [Stable Kernel and fact ownership delta](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
4. [Decision revisions](DECISIONS.md)

`verify_revision.py` is a repository validation helper. It is not a canonical Blueprint member or architecture authority.

## Revision metadata

The following metadata identifies this revision without Git. The metadata markers, keys, member entries, and Digest declaration are each required exactly once.

<!-- BLUEPRINT-METADATA-START -->
```yaml
metadata_version: veronica-blueprint-revision-metadata-v1
revision_id: veronica-blueprint-kernel-v1-revision-0003
canonicalization: veronica-blueprint-revision-c14n-v1
physical_representation: base_plus_delta
base_revision_id: veronica-blueprint-kernel-v1-revision-0002
base_blueprint_digest: sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06
digest_algorithm: sha-256
declared_digest: sha256:53d29edab3fb02ea611abed285dba8165aa9a8902da66d115a0889beb8bf204d
inherited_members:
  - spec/blueprint/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/DECISIONS.md
  - spec/blueprint/README.md
delta_members:
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/DECISIONS.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/README.md
```
<!-- BLUEPRINT-METADATA-END -->

The immutable binding for this Candidate revision is `(revision_id, declared_digest)`. This README binds the physical representation, exact base revision/Digest, inherited members, delta members, and their order. A different canonical byte, base binding, member declaration, or physical representation requires a new revision identity; this identity is never rebound.

## Resolution and canonicalization

`veronica-blueprint-revision-c14n-v1` is defined as follows:

1. The Candidate package is selected by its exact path. There is no registry, index, `current`, `latest`, directory scan, or fallback discovery rule.
2. The consumer supplies the base package explicitly. Its verified `revision_id` and Blueprint Digest must exactly match `base_revision_id` and `base_blueprint_digest`; any mismatch, missing base, additional base, cycle, or unrecognized representation is invalid.
3. This Candidate's effective member sequence is the declared `inherited_members` in order, followed by the declared `delta_members` in order. An inherited member is read only from the verified base package at its declared path. A delta member is read only from this Candidate package at its declared path. No member may be silently substituted, merged, or read from another package.
4. Every effective member is UTF-8 without a byte-order mark, uses LF line endings, and ends with exactly one LF. Invalid input is rejected rather than normalized.
5. The canonical representation of this README replaces the one exact `declared_digest:` line inside the unique metadata markers with `declared_digest: SELF_REFERENCE_EXCLUDED`, preserving all other bytes. Other effective members use their exact validated bytes.
6. The digest stream begins with `veronica-blueprint-revision-c14n-v1`, one NUL, the base-10 effective-member count, and one NUL. For each effective member in order, append its declared repository-relative path bytes, one NUL, its source token (`base` or `delta`) bytes, one NUL, its canonical byte length in base 10, one NUL, and its canonical bytes. Hash this stream with SHA-256 and prefix lowercase hexadecimal with `sha256:`.
7. The Candidate's `DECISIONS.md` declares and verifies each delta ADR with `veronica-adr-c14n-v2`. The effective ADR set is the base package's verified ADR set followed by the Candidate delta ADR set. Duplicate identities, a repeated base ADR, reordering, an undeclared payload, or cross-package payload substitution is invalid.

The complete portable independently verifiable revision set is the exact selected Candidate package plus the exact selected base package. It can be copied with no `.git` directory or online service. A base+delta representation avoids copying unchanged canonical members, but adds consumer responsibilities for exact base selection, availability, verification, lineage, and rollback. A future accepted revision may select a different representation only through a new BP00-owned revision and evidence-led ADR decision.

## Candidate boundary and future acceptance

This package has no `ACCEPTANCE_RECORD`. A Candidate digest, local verification, Git commit, Repository review, or plan status cannot imply acceptance. The Candidate must not carry the base package's AcceptanceRecord or trusted tuple.

After independent review with no unclosed blocker or major finding, a separately authorized D phase may create only `spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/ACCEPTANCE_RECORD`. It must bind this exact revision/Digest, the complete effective ADR set in order, and a new package-external trusted tuple. It cannot modify or reuse the base AcceptanceRecord.

## Verification

From an export root without Git, verify the Candidate and its explicit base package with:

```sh
python3 spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003/verify_revision.py \
  --root . \
  --candidate spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0003 \
  --base spec/blueprint \
  --base-trusted-authority-id veronica-repository-owner \
  --base-trusted-record-id f3af9c5f-598e-48bd-ae90-1958d144db06 \
  --base-trusted-record-digest sha256:8e4a9b39a8e2056d2ecb9d9a33da312d0234963b03671242641a4dfc997b9f2d
```

The helper statically recomputes the fixed base package's canonical and acceptance bindings against the caller-provided base trusted tuple, then verifies this Candidate's exact five-file boundary, metadata, delta ADRs, effective member stream, base binding, and Candidate AcceptanceRecord absence. It intentionally has no accepted-consumption mode for this Candidate by default. After separate D authorization creates the one locked AcceptanceRecord path, its `--require-accepted` mode verifies that record against the complete effective ADR set and a new revision-scoped trusted tuple.

## Fixture contract

| Fixture | Required result |
|---|---|
| Explicit Candidate and exact verified base package | Candidate integrity verifies without Git. |
| Missing, wrong, or modified base package | Reject before Candidate integrity is accepted. |
| Wrong, missing, or mismatched base trusted tuple | Reject base accepted consumption before Candidate integrity is accepted. |
| Resolver is asked to consume an undeclared Candidate or base member | Reject; only declared effective members are read. |
| Candidate delta changes while retaining its old declared Digest | Reject with a Candidate Digest mismatch. |
| Candidate copies the base AcceptanceRecord or contains its own AcceptanceRecord | Reject as a Candidate. |
| Duplicate, reordered, missing, or substituted effective ADR | Reject before Candidate integrity is accepted. |
| Extra revision directory, registry, `current`, or `latest` file | Ignore it; no discovery rule exists. |

The helper and these fixtures are Repository consistency checks, not Gate/Evidence, acceptance, or maturity results.
