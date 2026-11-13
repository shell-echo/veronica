# Veronica Owner Allocation and Exact Scenario Source Standalone Candidate

This package defines lifecycle-neutral architecture content for
`veronica-blueprint-kernel-v1-revision-0036`. Every canonical member and the full
ordered effective Decision Revision set are local. No earlier package, Git
object or discovered pointer is a base, authority lookup or verification input.

This profile assigns retained Memory records/cuts to BP01 Context Authority,
Provider original facts and acyclic configuration roles to BP02 Provider
Lifecycle Authority, and approval-use with OAD to one exact BP03 Operation
Authorization allocation key. It also selects exact immutable Scenario source
meaning without a Scenario-owned current/replacement/revocation fact. Original
source trust, lawful reads, current input validity, test/operation/resource/data
boundaries and all maturity conditions remain independent. It performs no real
issuance, service operation, formal acceptance or execution.

## Reading order

1. Verify the explicitly selected package.
2. [00_ARCHITECTURE_BASELINE](00_ARCHITECTURE_BASELINE.md)
3. [01_STABLE_KERNEL_AND_FACT_OWNERSHIP](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
4. [02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT](02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md)
5. [03_EXTENSION_PROVIDER_MODULE_AND_MODEL](03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md)
6. [04_SECURITY_TENANCY_AND_DATA_GOVERNANCE](04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md)
7. [05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT](05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md)
8. [06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE](06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md)
9. [07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY](07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md)
10. [08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY](08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md)
11. [09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION](09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md)
12. [10_KERNEL_WITNESS_AND_EVALUATION](10_KERNEL_WITNESS_AND_EVALUATION.md)
13. [11_ARCHITECTURE_ACCEPTANCE](11_ARCHITECTURE_ACCEPTANCE.md)
14. [12_EXTENSION_AND_KERNEL_FREEZE](12_EXTENSION_AND_KERNEL_FREEZE.md)
15. [DECISIONS](DECISIONS.md)

## Snapshot metadata

The metadata markers, one YAML fence, keys, ordered members, and Digest
declaration occur exactly once.

<!-- BLUEPRINT-METADATA-START -->
```yaml
metadata_version: veronica-blueprint-standalone-successor-metadata-v1
revision_id: veronica-blueprint-kernel-v1-revision-0036
canonicalization: veronica-blueprint-standalone-successor-c14n-v2
physical_representation: standalone_snapshot
digest_algorithm: sha-256
canonical_package_path: spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036
declared_digest: sha256:b5124a9739a55a8a3ed8ee3afd640078c51943e1061f8b1fd2967cd4ca3097a0
canonical_members:
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/02_AGENT_EXECUTION_CONTEXT_WORKSPACE_AND_MULTI_AGENT.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/03_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/04_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/05_TECHNICAL_USAGE_BUDGET_AND_SETTLEMENT.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/06_DATA_CONVERSATION_MEMORY_AND_DELETION_GOVERNANCE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/07_UNTRUSTED_CONTENT_SKILL_AND_ARTIFACT_SECURITY.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/08_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/09_CAPABILITY_LIFECYCLE_AND_QUALIFICATION.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/10_KERNEL_WITNESS_AND_EVALUATION.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/11_ARCHITECTURE_ACCEPTANCE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/12_EXTENSION_AND_KERNEL_FREEZE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/DECISIONS.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/README.md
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

The local inherited comparison declaration contains all 60 effective entries
selected for this successor. The complete local effective set remains 60.
Exactly five explicit replacements bind ADR-BP01-004-R2 to ADR-BP01-004-R1,
ADR-BP02-004-R2 to ADR-BP02-004-R1, ADR-BP03-002-R2 to ADR-BP03-002-R1,
ADR-BP02R3-001-R2 to ADR-BP02R3-001-R1 and ADR-BP05-001-R2 to ADR-BP05-001-R1
in their inherited positions. The other 55 identities, Digests, canonical payloads
and relative order remain unchanged locally. Targets are not effective payloads
and no ADR is appended. Every current input is local; there is no old package or
payload lookup. Replacement follows ADR-BP00-008-R4, not suffix, family, path,
directory or Git inference.

## Candidate and acceptance boundary

This is a Blueprint Candidate. Integrity verifies only the explicit selected
package and makes no acceptance, trusted-tuple, lifecycle, implementation, Gate,
Evidence, or maturity claim. No AcceptanceRecord or package-external trusted
tuple is created by this Candidate. A later separately authorized lifecycle slice
may create a noncanonical revision-scoped `ACCEPTANCE_RECORD` at
`spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0036/ACCEPTANCE_RECORD`
and a separate package-external trusted tuple to bind the exact revision identity,
Blueprint Digest, and final complete ordered effective ADR identity/Digest set.

A Digest match, helper result, Git fact, Repository review, repository state, or
commit never substitutes for acceptance or trust authority. Rollback is an
authorized explicit selection and independent verification of another immutable
package. There is no fallback, auto-upgrade, merge, reconstruction, or mutable
current pointer.
