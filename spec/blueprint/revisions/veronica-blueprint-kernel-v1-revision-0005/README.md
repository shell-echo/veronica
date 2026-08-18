# Veronica Blueprint Recursive Revision

This directory defines the lifecycle-neutral architecture content for
`veronica-blueprint-kernel-v1-revision-0005`. It is resolved only from the
explicit selected package, its explicit r2 dependency closure, and its
separately labelled r4 historical-authority closure. Repository state and Git
are not resolution or lifecycle inputs.

## Reading order

1. Verify the explicit r2 dependency package and r4 historical-authority
   package with their separately supplied records and trusted tuples.
2. [Architecture baseline delta](00_ARCHITECTURE_BASELINE.md)
3. [Stable Kernel and fact ownership delta](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
4. [Decision revision](DECISIONS.md)

`verify_revision.py` is noncanonical and non-authoritative. It only checks the
declared deterministic relationship from explicit transport inputs.

## Revision metadata

The following raw-byte metadata is a unique fenced block. It is parsed only by
the `veronica-blueprint-revision-metadata-v2` grammar; a generic YAML parser is
not an alternative interpretation.

<!-- BLUEPRINT-METADATA-START -->
```yaml
metadata_version: veronica-blueprint-revision-metadata-v2
revision_id: veronica-blueprint-kernel-v1-revision-0005
canonical_package_prefix: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005
canonicalization: veronica-blueprint-revision-c14n-v2
physical_representation: base_plus_delta
direct_base_revision_id: veronica-blueprint-kernel-v1-revision-0002
direct_base_blueprint_digest: sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06
digest_algorithm: sha-256
declared_digest: sha256:7ecbf7dd67ca46455f52e701322c51b133aa7a3435b9a382db1bd5b6e2731b59
dependency_closure:
  - revision_id: veronica-blueprint-kernel-v1-revision-0002
    blueprint_digest: sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06
historical_authority_closure:
  - revision_id: veronica-blueprint-kernel-v1-revision-0004
    blueprint_digest: sha256:bbba8e5c53218dec92c6cab1f6cc8e118eb1f34e286ee7fb402ea44901fa082b
    adr_id: ADR-BP00-006-R2
    adr_digest: sha256:9c96ca86d0b0e14295b891f53f1d293c31e0da44b067002fb297680ae5d3aeae
inherited_members:
  - canonical_path: spec/blueprint/00_ARCHITECTURE_BASELINE.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0002
  - canonical_path: spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0002
  - canonical_path: spec/blueprint/DECISIONS.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0002
  - canonical_path: spec/blueprint/README.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0002
delta_members:
  - canonical_path: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/00_ARCHITECTURE_BASELINE.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0005
  - canonical_path: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0005
  - canonical_path: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/DECISIONS.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0005
  - canonical_path: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0005/README.md
    source_revision_id: veronica-blueprint-kernel-v1-revision-0005
member_replacements: []
delta_adr_bindings:
  - adr_id: ADR-BP00-006-R3
    adr_digest: sha256:99cc1bcf9e2cc01b7a06ef4d6ad686f87936d71eaf568032298c7855375a4d9f
adr_replacements:
  - replacement_adr_id: ADR-BP00-006-R3
    target_kind: historical_authority
    historical_revision_id: veronica-blueprint-kernel-v1-revision-0004
    target_adr_id: ADR-BP00-006-R2
    target_adr_digest: sha256:9c96ca86d0b0e14295b891f53f1d293c31e0da44b067002fb297680ae5d3aeae
```
<!-- BLUEPRINT-METADATA-END -->

The immutable content binding is `(revision_id, declared_digest)`. Every
canonical member is strict UTF-8 without BOM, LF-only, and has exactly one
trailing LF. The selected README's sole metadata `declared_digest:` value is
replaced by `SELF_REFERENCE_EXCLUDED` only for its canonical representation.

## Canonicalization and resolution

The v2 Digest stream is the ASCII domain separator
`veronica-blueprint-revision-c14n-v2`, one NUL, dependency-closure count, one
NUL; each dependency identity and Digest with one NUL after each; historical
authority count, one NUL; each historical revision identity, Blueprint Digest,
ADR identity, and ADR Digest with one NUL after each; final effective-member
count, one NUL; then each final member path, origin revision, byte length, and
canonical bytes with one NUL after each field other than member bytes; then
final effective-ADR count, one NUL, followed by each ADR identity and Digest
with one NUL after each. Integers are ASCII decimal without leading zeroes.

Each explicit package-map root is a non-symlink absolute lexical-normal-form
transport locator. A declared canonical path is resolved only by the verified
origin prefix-to-root mapping. The selected dependency closure resolves
inheritance; the r4 historical-authority closure resolves only the R2-006
target. r4 is not otherwise part of r5 composition or lifecycle input.

## Record and trust boundary

This package contains no AcceptanceRecord. A later separate protocol action
may bind this exact identity, Digest, and final complete ordered ADR set with a
revision-scoped record and package-external trusted tuple. Local verification,
Git, package location, review, or a Digest match cannot supply that authority.

## Verification

The noncanonical helper requires one explicit selected package tuple, ordered
r2 dependency trust input, and ordered r4 historical-authority trust input.
It verifies CandidateIntegrity without making a lifecycle determination. Its
optional selected-record mode exists only for later exact record and trusted
tuple verification.

## Fixture boundary

Positive and negative fixtures are external to this package. They must cover
bootstrap and recursive resolution, relocated no-Git exports, origins,
replacement completion, explicit rollback, malformed metadata, closure and
tuple failures, path/root escape, source substitution, replacement conflicts,
and superseded record bindings. No registry, discovery, or fallback fixture
may become a resolution mechanism.
