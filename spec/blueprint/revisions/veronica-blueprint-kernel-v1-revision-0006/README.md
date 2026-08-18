# Veronica Blueprint Snapshot

This directory defines the complete, lifecycle-neutral architecture content for
`veronica-blueprint-kernel-v1-revision-0006`. It is a standalone snapshot: all
canonical members and the complete ordered effective ADR set are in this package.
No earlier revision package is a base, dependency, historical-authority source,
Digest input, verifier input, record input, or trusted-tuple input.

## Reading order

1. Verify this explicitly selected package.
2. [Architecture baseline](00_ARCHITECTURE_BASELINE.md)
3. [Stable Kernel and fact ownership](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
4. [Decision revisions](DECISIONS.md)

`verify_revision.py` is a noncanonical Repository consistency helper. It is not
Blueprint architecture authority, lifecycle authority, or an acceptance authority.

## Snapshot metadata

The following self-contained metadata identifies this selected snapshot without
Git. The metadata markers, keys, member entries, and Digest declaration occur
exactly once.

<!-- BLUEPRINT-METADATA-START -->
```yaml
metadata_version: veronica-blueprint-snapshot-metadata-v1
revision_id: veronica-blueprint-kernel-v1-revision-0006
canonicalization: veronica-blueprint-snapshot-c14n-v1
physical_representation: standalone_snapshot
digest_algorithm: sha-256
declared_digest: sha256:630c161d397a5ba9af4819b27662e3f61cec19a50998f2c27cefc9b6bc7dac0f
canonical_members:
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/DECISIONS.md
  - spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/README.md
```
<!-- BLUEPRINT-METADATA-END -->

The immutable content binding is `(revision_id, declared_digest)`. The identity is
authority-issued and opaque; it is not content-addressed and does not carry a
lifecycle conclusion. A changed canonical byte, member declaration, metadata
version, or canonicalization requires a distinct revision identity. An identity is
never rebound.

## Selected-snapshot resolution

A consumer explicitly provides `(revision_id, expected_blueprint_digest,
package_root)`. `package_root` only locates the selected package in an export; it
does not identify the revision. The consumer rejects absent or mismatched expected
identity/Digest before reporting integrity.

There is no base revision, recursive dependency closure, inherited member,
inherited ADR, origin provenance, historical-authority input, registry/index,
`current`, `latest`, sibling discovery, directory scan, fallback, automatic upgrade,
or Git input. A consumer that needs another revision selects and verifies that
package independently under its authorized policy.

## Canonicalization and Digest

`veronica-blueprint-snapshot-c14n-v1` is defined as follows:

1. Metadata declares exactly the four canonical members in the order shown above.
   A member is read only from the selected package at its declared
   repository-relative path. No path is inferred, substituted, merged, or read
   from another package.
2. Every canonical member is UTF-8 without a byte-order mark, uses LF line endings,
   and ends with exactly one LF. Invalid input is rejected rather than normalized.
3. The canonical representation of this README replaces only the one exact
   `declared_digest:` line within the unique metadata markers with
   `declared_digest: SELF_REFERENCE_EXCLUDED`, preserving every other byte. Other
   members use their exact validated bytes.
4. The Digest stream begins with `veronica-blueprint-snapshot-c14n-v1`, one NUL,
   the base-10 member count, and one NUL. For every member in declared order,
   append the declared repository-relative path bytes, one NUL, its canonical byte
   length in base 10 without leading zeroes, one NUL, and its canonical bytes.
   Hash the stream with SHA-256 and encode lowercase hexadecimal prefixed by
   `sha256:`.
5. `DECISIONS.md` declares the complete ordered effective ADR set. Each payload is
   independently verified with `veronica-adr-c14n-v2`; its declaration and payload
   are canonical bytes in the enclosing Blueprint Digest. No prior package is
   consulted to resolve, validate, order, or replace an ADR.
6. The verifier, an AcceptanceRecord, Git data, Repository ProjectControl,
   translations, and every undeclared file are nonmembers. A nonmember cannot be
   discovered or silently promoted into canonical content.

## Acceptance protocol boundary

Canonical integrity, acceptance integrity, and package-external trust are
separate. A future AcceptanceRecord is a noncanonical, revision-scoped artifact at
`ACCEPTANCE_RECORD` in this selected package. It binds one exact revision/Digest
and the complete ordered ADR identity/Digest set. The record uses
`veronica-blueprint-acceptance-v1`, strict UTF-8/LF/exactly-one-final-LF bytes,
and this exact field order:

```text
acceptance_record_version: veronica-blueprint-acceptance-v1
acceptance_record_id: <authority-issued-opaque-id>
decision: accepted
authority_id: <acceptance-authority-id>
blueprint_revision_id: <exact-revision-id>
blueprint_digest: sha256:<64-lowercase-hex>
adr_decision_revision: <exact-adr-id> sha256:<64-lowercase-hex>
adr_decision_revision: <repeat-for-every-declared-adr-in-declaration-order>
declared_record_digest: sha256:<64-lowercase-hex>
```

`veronica-blueprint-acceptance-c14n-v1` replaces the one final
`declared_record_digest:` line with
`declared_record_digest: SELF_REFERENCE_EXCLUDED`, prefixes the resulting bytes
with the canonicalization identifier, one NUL, the base-10 byte length, and one
NUL, then hashes the stream with SHA-256.

A consumer may treat this snapshot as accepted only after it verifies canonical
content and ADRs, exactly one matching record, and package-external trusted input
for the exact authority identity, record identity, and expected record Digest.
Missing trust input, a missing or conflicting record, an unknown decision,
duplicate/missing/reordered/extra ADR bindings, or any mismatch fails closed. A
Digest match, Git metadata, package location, Repository status, local verifier,
review, or commit does not substitute for a record, trusted input, acceptance, or
lifecycle authority.

## Verification

From an export root without Git, verify the explicitly selected candidate package
with:

```sh
python3 spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006/verify_revision.py \
  --root . \
  --candidate spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0006 \
  --expected-revision-id veronica-blueprint-kernel-v1-revision-0006 \
  --expected-blueprint-digest <selected-blueprint-digest>
```

The helper validates only this selected package. Its candidate-integrity output
does not claim acceptance. Later accepted-consumption mode additionally requires a
record and an external trusted authority/record/Digest tuple.

## Fixture contract

| Fixture | Required result |
|---|---|
| Exact selected snapshot tuple in an export without `.git` | Verify the four canonical members, all declared ADRs, and the Blueprint Digest. |
| Wrong expected revision identity or Blueprint Digest | Reject before reporting integrity. |
| Missing, duplicate, reordered, substituted, changed, path-escaping, symlinked, or nonregular canonical member | Reject; no discovery or fallback is permitted. |
| Malformed metadata, malformed/incomplete ADR declarations, invalid encoding, BOM, CR, or invalid final LF | Reject without normalization. |
| An undeclared file, sibling package, registry, `current`, `latest`, Git fact, base package, historical record, or historical tuple is used as input | Reject the verification design; selected-snapshot verification has no such input. |
| Accepted-consumption mode has a missing, cross-revision, reordered, duplicate, or Digest-mismatched record/tuple | Reject without inferring lifecycle authority. |

## Authority boundary

The normative authority order is Blueprint, then Contract, then Application. This
snapshot does not define Contract artifacts, Application implementation, Module
lifecycle, Gate/Evidence, BP01 execution semantics, BP02-BP05 scope, or platform
maturity. A Candidate has no AcceptanceRecord and is not accepted solely because
its canonical bytes, local verifier, review, or Repository provenance are valid.
