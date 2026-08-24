# Veronica BP04 Control-plane Reliability and Operability Standalone Successor Snapshot

This directory defines the lifecycle-neutral architecture content for
`veronica-blueprint-kernel-v1-revision-0024`. It is one standalone successor
snapshot: every canonical member and the complete ordered effective Decision
Revision set are local to this package. No earlier package is a base, dependency,
historical authority source, Digest input, verifier input, record input, or
trusted-tuple input.

## Reading order

1. Verify one explicitly selected package.
2. [Architecture baseline](00_ARCHITECTURE_BASELINE.md)
3. [Stable Kernel and fact ownership](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
4. [Agent execution Context Workspace and multi-agent architecture](02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md)
5. [Capability Provider Artifact transformation and Skill content](03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)
6. [Authorization control and Credential boundary](04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md)
7. [Technical Usage Budget and settlement boundary](05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md)
8. [Data, Conversation, Memory, and deletion governance](06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md)
9. [Untrusted content, Skill, and Artifact security](07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md)
10. [Control-plane reliability and operability](08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)
11. [Decision revisions](DECISIONS.md)

## Snapshot metadata

The metadata markers, one YAML fence, keys, ordered members, and Digest
declaration occur exactly once.

<!-- BLUEPRINT-METADATA-START -->
```yaml
metadata_version: veronica-blueprint-standalone-successor-metadata-v1
revision_id: veronica-blueprint-kernel-v1-revision-0024
canonicalization: veronica-blueprint-standalone-successor-c14n-v2
physical_representation: standalone_snapshot
digest_algorithm: sha-256
canonical_package_path: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024
declared_digest: sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607
canonical_members:
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/DECISIONS.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/README.md
```
<!-- BLUEPRINT-METADATA-END -->

The immutable content binding is `(revision_id, declared_digest)`. The revision
identity is authority-issued and opaque rather than content-addressed. A changed
canonical byte, member declaration, metadata version, or canonicalization requires
a distinct BlueprintRevision; a changed Decision Revision payload requires a
distinct Decision Revision. An issued identity is never rebound.

## Explicit selection and portable resolution

A consumer supplies exactly `(revision_id, expected_blueprint_digest,
export_root)`. Metadata must match the selected revision identity, and its
declared Digest must match the supplied expected Digest before integrity is
reported. The canonical package path is exactly
`spec/blueprint/revisions/<revision_id>` with the metadata identity substituted
literally. Every canonical member key begins with that path and resolves only as
`export_root / canonical_member_key`.

`export_root` is a physical transport directory only. It is not an identity,
canonical member, Digest input, path-rewriting rule, package locator, or authority
input. Moving the export root without changing canonical keys preserves the
Digest. Moving the package inside the export, accepting a separate package
locator, suffix matching, or guessing a layout fails closed.

Canonical paths are normalized POSIX-relative text. Empty paths, absolute paths,
backslashes, NUL, duplicate separators, dot, dot-dot, escape, symlink path
components, nonregular members, and two declarations that resolve to one member
are rejected. A verifier reads no Git data, network resource, registry, base
package, ancestor closure, sibling package, historical package, `latest`,
`current`, or filesystem discovery input.

## Metadata and canonical Digest

The metadata block is bounded by the ASCII marker lines
`<!-- BLUEPRINT-METADATA-START -->` and `<!-- BLUEPRINT-METADATA-END -->`. Its
opening fence is exactly three ASCII grave accents, `yaml`, and LF; its closing
fence is exactly three ASCII grave accents and LF. The keys occur in the order
shown above with no blank lines, comments, quoting, aliases, duplicate or unknown
fields, or alternate whitespace. Member keys are unique, ordered, under the
declared canonical package path, and include package-root `README.md` and
`DECISIONS.md` exactly once.

Every canonical member is UTF-8 without BOM, uses LF line endings, and has exactly
one final LF. The canonical representation of this README replaces only the one
metadata line:

```text
declared_digest: sha256:<64-lowercase-hex>
```

with:

```text
declared_digest: SELF_REFERENCE_EXCLUDED
```

Every other canonical byte is used as written. The Blueprint Digest is SHA-256
over the exact byte-framed stream:

```text
veronica-blueprint-standalone-successor-c14n-v2 NUL
decimal-byte-length(metadata_version) NUL metadata_version NUL
decimal-byte-length(canonicalization) NUL canonicalization NUL
decimal-byte-length(revision_id) NUL revision_id NUL
decimal-member-count NUL
for each canonical member in declared order:
  decimal-byte-length(canonical-member-key) NUL canonical-member-key NUL
  decimal-byte-length(canonical-member-bytes) NUL canonical-member-bytes NUL
```

Decimal values are base 10 without sign or leading zeroes except `0`; member count
is positive. The output is lowercase `sha256:` followed by hexadecimal. The
AcceptanceRecord, trusted tuple, Git data, ProjectControl, review verdict,
physical export root, helper, and every nonmember are outside this Digest.

## Local effective ADR snapshot

`DECISIONS.md` contains every local canonical payload for the final complete
ordered effective Decision Revision set. It uses `veronica-adr-c14n-v2` for every
payload and the inherited/effective/replacement declaration grammar fixed by
`ADR-BP00-008-R4`. No resolver reads an earlier Decision file, base, historical
package, Git object, ADR family/name, numeric suffix, directory order, registry,
`latest`, or `current` to obtain, replace, order, or validate an ADR.

The local inherited comparison declaration is the complete forty-six-entry r23
Candidate effective sequence: `ADR-BP00-001-R2` through `ADR-BP00-007-R2`, then
`ADR-BP00-008-R4`, followed by `ADR-BP01-001-R1` through `ADR-BP01-008-R1`,
then `ADR-BP02-001-R1` through `ADR-BP02-007-R1`, followed by
`ADR-BP03-001-R1`, `ADR-BP03-002-R1`, and `ADR-BP03-003-R1`, then
`ADR-BP03R1-001-R1`, `ADR-BP03R1-002-R1`, and `ADR-BP03R1-003-R1`, followed by
`ADR-BP03R2-001-R1`, `ADR-BP03R2-002-R2`, `ADR-BP03R2-003-R2`, and
`ADR-BP03R2-004-R2`, followed by `ADR-BP03R3-001-R1` through
`ADR-BP03R3-004-R1`, then `ADR-BP04-001-R1` through `ADR-BP04-009-R1`. The
final effective sequence preserves all forty-six local payloads in the same
order and appends nothing. The replacement declaration is empty. This is an
authoring comparison only: no resolver reads r23, and the declaration does not
make r23 a base, dependency, authority, canonical source, Digest input,
verifier input, record input, or trusted-tuple input.

## Candidate and acceptance boundary

This is a Blueprint Candidate. Integrity verifies only the explicit selected
package and makes no acceptance, trusted-tuple, lifecycle, implementation, Gate,
Evidence, or maturity claim. No AcceptanceRecord or package-external trusted
tuple is created by this Candidate. A later separately authorized lifecycle slice
may create a noncanonical revision-scoped `ACCEPTANCE_RECORD` at
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0024/ACCEPTANCE_RECORD`
and a separate package-external trusted tuple to bind the exact revision identity,
Blueprint Digest, and final complete ordered effective ADR identity/Digest set.

A Digest match, helper result, Git fact, Repository review, repository state, or
commit never substitutes for acceptance or trust authority. Rollback is an
authorized explicit selection and independent verification of another immutable
package. There is no fallback, auto-upgrade, merge, reconstruction, or mutable
current pointer.
