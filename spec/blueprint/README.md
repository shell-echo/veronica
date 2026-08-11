# Veronica Blueprint Revision

This directory is the canonical architecture root for Veronica. The canonical revision content is lifecycle-neutral: it defines architecture and content identity but does not claim Candidate review status or acceptance. Repository ProjectControl records Candidate and review state outside the canonical member set, while downstream authority requires the separate AcceptanceRecord described below.

## Reading order

1. [Architecture baseline](00_ARCHITECTURE_BASELINE.md)
2. [Stable Kernel and fact ownership](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
3. [Decision revisions](DECISIONS.md)

`AGENTS.md` governs repository collaboration in this directory. `verify_revision.py` is the self-contained validation helper. Neither file is a canonical Blueprint member.

## Revision metadata

The following self-contained metadata identifies this revision without Git. The metadata markers, keys, member entries, and Digest declaration are each required exactly once.

<!-- BLUEPRINT-METADATA-START -->
```yaml
metadata_version: veronica-blueprint-metadata-v2
revision_id: veronica-blueprint-kernel-v1-revision-0002
canonicalization: veronica-blueprint-c14n-v2
digest_algorithm: sha-256
declared_digest: sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06
canonical_members:
  - spec/blueprint/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/DECISIONS.md
  - spec/blueprint/README.md
```
<!-- BLUEPRINT-METADATA-END -->

The `revision_id` is an authority-issued opaque identity. It is not content-addressed, and lexical fragments in the identity carry no lifecycle authority. Its immutable content binding is the pair `(revision_id, declared_digest)`. Any canonical content change receives a new identity; an existing identity is never rebound to different canonical content.

## Canonicalization and Digest

`veronica-blueprint-c14n-v2` is defined as follows:

1. Every canonical member is UTF-8 without a byte-order mark, uses LF line endings, and ends with exactly one LF. Invalid UTF-8, a CR byte, a missing final LF, or more than one trailing LF is invalid input rather than content to normalize.
2. Members are ordered exactly as declared above. The declaration must contain unique normalized repository-relative paths in ascending UTF-8 byte order.
3. The canonical representation of `spec/blueprint/README.md` replaces the one exact `declared_digest:` line inside the unique metadata markers with `declared_digest: SELF_REFERENCE_EXCLUDED`, preserving LF. No lifecycle field is present or excluded. Every other README byte remains canonical.
4. Every other member's canonical representation is its exact validated file bytes.
5. For each member, append to the canonical byte stream: its repository-relative path bytes, one NUL, the base-10 byte length of its canonical representation without leading zeroes, one NUL, then the canonical representation bytes.
6. Hash the resulting stream with SHA-256 and encode the result as lowercase hexadecimal prefixed by `sha256:`.
7. `AGENTS.md`, `verify_revision.py`, an AcceptanceRecord, repository metadata, ProjectControl files, translations, and every undeclared file are non-members.

From an export root, this command validates encoding, metadata and marker uniqueness, every ADR, the member set, and the declared Blueprint Digest without Git:

```sh
python3 spec/blueprint/verify_revision.py --root .
```

The verifier performs extraction and hashing in one process. It never normalizes rejected input, and an extraction, validation, read, or hash-preparation failure terminates with a nonzero status rather than flowing through a later pipeline stage.

ADR Decision Revision identities and Digests are independently declared and verified in `DECISIONS.md`. Their declarations are canonical bytes inside the enclosing Blueprint stream, so ADR verification precedes Blueprint verification.

## AcceptanceRecord and consumption

Acceptance does not edit this lifecycle-neutral revision. A future acceptance action creates exactly one immutable, VCS-neutral AcceptanceRecord at `spec/blueprint/ACCEPTANCE_RECORD`; that file is not a canonical Blueprint member and is absent from a Candidate-only package. The record uses `veronica-blueprint-acceptance-v1`, strict UTF-8/LF/exactly-one-final-LF bytes, and this exact field order:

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

`veronica-blueprint-acceptance-c14n-v1` replaces the one final `declared_record_digest:` line with `declared_record_digest: SELF_REFERENCE_EXCLUDED`, prefixes the resulting bytes with the canonicalization identifier, one NUL, the base-10 byte length, and one NUL, then hashes the stream with SHA-256. The record must bind the exact BlueprintRevision identity and Digest plus every declared ADR Decision Revision identity and Digest exactly once and in declaration order. Only `decision: accepted` is defined. Candidate state is represented by no AcceptanceRecord; `candidate`, an unknown decision, duplicate keys, duplicate ADRs, missing bindings, extra bindings, or conflicting records are invalid.

A consumer may treat the revision as accepted only after all of these checks succeed in order:

1. the canonical Blueprint and every ADR pass the core integrity verifier;
2. exactly one AcceptanceRecord is presented and its own declared Digest matches its canonical bytes;
3. its Blueprint and complete ADR bindings exactly match the verified package;
4. package-external trusted input identifies the exact acceptance authority, AcceptanceRecord identity, and trusted expected AcceptanceRecord Digest;
5. the trusted values match the record and the consumer's authorized acceptance policy.

Missing trust input, a missing record, multiple or conflicting records, any identity/Digest mismatch, an unknown decision, or any tampering fails closed. When a trusted input is available, the consumer form is:

```sh
python3 spec/blueprint/verify_revision.py --root . --require-accepted \
  --acceptance-record spec/blueprint/ACCEPTANCE_RECORD \
  --trusted-authority-id '<trusted-authority-id>' \
  --trusted-record-id '<trusted-record-id>' \
  --trusted-record-digest 'sha256:<trusted-64-lowercase-hex>'
```

The in-package Blueprint, ADR, and AcceptanceRecord declarations prove internal integrity only. They do not establish who issued the bytes. The package-external trusted input supplies the authenticity/release-trust decision; a future authority may realize it through a signed expected Digest or Attestation, but BP00 does not select that mechanism.

## Self-contained fixture contract

The BP00 consistency fixture has these required outcomes:

| Fixture | Expected result |
|---|---|
| Compute the Blueprint and every ADR twice from the same export | Both runs equal all declared Digests. |
| Change a canonical member, revision identity, ADR payload, or ADR declaration while retaining the old applicable declaration | Reject with a Digest mismatch. |
| Add, modify, then delete `spec/blueprint/nonmember-fixture.txt` | Every recomputation remains equal to the declared Blueprint Digest. |
| Copy the declared members and verifier to a directory with no `.git` | Resolve all identities and verify all Digests without repository data. |
| Supply missing final LF, surplus final LF, CRLF, BOM, or invalid UTF-8 in a canonical member | Reject nonzero without normalization. |
| Supply duplicate or missing Blueprint metadata markers/fields or ADR declaration/payload markers | Reject nonzero; no later consumer can hide the failure. |
| Present one trusted AcceptanceRecord matching the Blueprint and all ADR bindings | Verify accepted consumption without changing the Blueprint or ADR bytes. |
| Omit the record or trust input; use candidate/unknown decision; mismatch an identity/Digest; duplicate/conflict a record or ADR binding; or tamper with record bytes | Reject accepted consumption nonzero. |
| Change optional Git provenance associated outside the package | Identity, Digest, acceptance binding, resolution, and applicability inputs remain unchanged. |

## Authority boundary

The normative authority order is Blueprint, then Contract, then Application. Repository plan status, local validation, review, and commits are not canonical members and are not platform Gate or Evidence facts. This revision is consumable as Blueprint authority only through the AcceptanceRecord and trusted-input sequence above; a Digest match alone never grants lifecycle authority.

Unknown identities, missing members, unknown canonicalization, unresolved ADR binding, missing applicability mapping, or any missing or contradictory acceptance input fails closed. Git may record provenance, but removing `.git` loses no unique current architecture meaning or acceptance binding.
