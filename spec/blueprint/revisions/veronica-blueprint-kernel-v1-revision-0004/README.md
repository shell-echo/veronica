# Veronica Blueprint Revision

This directory defines the immutable architecture content for `veronica-blueprint-kernel-v1-revision-0004`. Its canonical content is lifecycle-neutral: it defines revision composition, content identity, and protocol boundaries without making a lifecycle determination. Repository ProjectControl is outside the canonical member set.

## Reading order

1. Verify and read the explicit [base package entry](../../README.md).
2. [Architecture baseline delta](00_ARCHITECTURE_BASELINE.md)
3. [Stable Kernel and fact ownership delta](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
4. [Decision revisions](DECISIONS.md)

`verify_revision.py` is a Repository validation helper. It is not a canonical Blueprint member or architecture authority.

## Revision metadata

The following self-contained metadata identifies this revision without Git. The metadata markers, keys, member entries, and Digest declaration occur exactly once.

<!-- BLUEPRINT-METADATA-START -->
```yaml
metadata_version: veronica-blueprint-revision-metadata-v1
revision_id: veronica-blueprint-kernel-v1-revision-0004
canonicalization: veronica-blueprint-revision-c14n-v1
physical_representation: base_plus_delta
base_revision_id: veronica-blueprint-kernel-v1-revision-0002
base_blueprint_digest: sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06
digest_algorithm: sha-256
declared_digest: sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b
inherited_members:
  - spec/blueprint/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/DECISIONS.md
  - spec/blueprint/README.md
delta_members:
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/DECISIONS.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/README.md
```
<!-- BLUEPRINT-METADATA-END -->

The immutable binding for this revision is `(revision_id, declared_digest)`. A different canonical byte, base binding, member declaration, or physical representation requires a distinct revision identity; an identity is never rebound.

## Canonicalization and resolution

`veronica-blueprint-revision-c14n-v1` is defined as follows:

1. The revision package is selected only by its exact declared path. There is no registry, index, `current`, `latest`, directory scan, fallback, or implicit discovery rule.
2. The consumer supplies one base package explicitly. Its verified `revision_id` and Blueprint Digest must match `base_revision_id` and `base_blueprint_digest` exactly; a missing, additional, cyclic, mismatched, or unrecognized base/representation is invalid.
3. The effective member sequence is the declared `inherited_members` in order, followed by the declared `delta_members` in order. An inherited member is read only from the verified base package at its declared repository-relative path. A delta member is read only from this revision package at its declared repository-relative path. No member may be substituted, merged, or read from another package.
4. Every effective member is UTF-8 without a byte-order mark, uses LF line endings, and ends with exactly one LF. Invalid input is rejected rather than normalized.
5. The canonical representation of this README replaces the one exact `declared_digest:` line inside the unique metadata markers with `declared_digest: SELF_REFERENCE_EXCLUDED`, preserving all other bytes. Other effective members use their exact validated bytes.
6. The Digest stream begins with `veronica-blueprint-revision-c14n-v1`, one NUL, the base-10 effective-member count, and one NUL. For each effective member in order, append its declared repository-relative path bytes, one NUL, its source token (`base` or `delta`) bytes, one NUL, its canonical byte length in base 10 without leading zeroes, one NUL, and its canonical bytes. Hash the stream with SHA-256 and encode lowercase hexadecimal prefixed by `sha256:`.
7. `DECISIONS.md` declares delta ADR payloads using `veronica-adr-c14n-v2`. The effective ADR set is the verified base ADR set followed by the delta ADR set. A duplicate, repeated base ADR, reordering, omission, undeclared payload, or cross-package substitution is invalid.

Only the eight declared effective members are canonical. An AcceptanceRecord, the verifier, and every undeclared file are nonmembers.

## Acceptance protocol boundary

Canonical integrity, acceptance integrity, and package-external trust are distinct. An AcceptanceRecord is a nonmember protocol artifact that binds one exact revision/Digest and the complete effective ADR set in declaration order. Package-external trust identifies the authority, record identity, and expected record Digest for that exact binding. A verifier, Git metadata, Repository status, review, directory location, or Digest match cannot supply either protocol input or lifecycle authority.

## Verification

From an export root without Git, verify this package and its explicit base package with:

```sh
python3 spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004/verify_revision.py \
  --root . \
  --candidate spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0004 \
  --base spec/blueprint \
  --base-trusted-authority-id veronica-repository-owner \
  --base-trusted-record-id f3af9c5f-598e-48bd-ae90-1958d144db06 \
  --base-trusted-record-digest sha256:8e4a9b39a8e2056d2ecb9d9a33da312d0234963b03671242641a4dfc997b9f2d
```

The helper verifies the fixed base package and the exact five-file r4 boundary. Its output is Repository consistency evidence and does not establish acceptance, trust, Gate/Evidence, or maturity.

## Fixture contract

| Fixture | Required result |
|---|---|
| Exact revision package with the exact verified base package | Resolve the eight declared effective members and recompute every declared Digest without Git. |
| Missing, altered, wrong-identity, wrong-Digest, second, or r3 base | Reject before r4 content integrity is reported. |
| Undeclared member, duplicate path, reordered source, path escape, symlink, or nonregular entry | Reject; only the locked member boundary is read. |
| Registry, `current`, `latest`, directory scan, Git relation, or sibling revision is used as an input | Reject; explicit selection and the exact base are required. |
| R1 is declared as an effective ADR, or an ADR is missing, duplicated, reordered, or substituted | Reject; the effective ADR set is base five plus R2 only. |
| An AcceptanceRecord or tuple is supplied outside its applicable protocol mode | Reject without inferring lifecycle authority. |
| A delta canonical member contains a lifecycle-status term | Reject; canonical content remains lifecycle-neutral. |

## Authority boundary

The normative authority order is Blueprint, then Contract, then Application. This revision does not define Contract artifacts, Application implementation, Module lifecycle, Gate/Evidence, BP01 execution semantics, BP02-BP05 scope, or platform maturity. Downstream consumption requires its own applicable protocol and authorization inputs.
