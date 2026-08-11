# Veronica Blueprint Candidate

This directory is the canonical architecture root for Veronica. It currently contains the BP00 Candidate only. It is independently reviewable but not accepted, frozen, or usable as authority for Contract or Application work until the repository owner completes the separate review and acceptance process.

## Reading order

1. [Architecture baseline](00_ARCHITECTURE_BASELINE.md)
2. [Stable Kernel and fact ownership](01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md)
3. [Decision revisions](DECISIONS.md)

`AGENTS.md` governs repository collaboration in this directory and is not a canonical Blueprint member.

## Revision metadata

The following self-contained metadata identifies this candidate without Git:

```yaml
metadata_version: veronica-blueprint-metadata-v1
revision_id: veronica-blueprint-kernel-v1-candidate-0001
lifecycle: candidate
canonicalization: veronica-blueprint-c14n-v1
digest_algorithm: sha-256
declared_digest: sha256:f4ff723de699fa031b79c938585678457ee2b4f5b3a7ab60ab5181e05e1a0374
canonical_members:
  - spec/blueprint/00_ARCHITECTURE_BASELINE.md
  - spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
  - spec/blueprint/DECISIONS.md
  - spec/blueprint/README.md
```

The `revision_id` is an authority-issued opaque identity. It is not content-addressed. Its binding is the pair `(revision_id, declared_digest)` in this metadata. A later revision receives a new identity; an existing identity is never rebound to different canonical content. The `candidate` lifecycle is descriptive metadata and grants no acceptance or downstream consumption authority.

## Canonicalization and Digest

`veronica-blueprint-c14n-v1` is defined as follows:

1. Every canonical member is UTF-8 without a byte-order mark, uses LF line endings, and ends with exactly one LF. No other Unicode or whitespace normalization is performed.
2. Members are ordered exactly as declared above. The order is part of this canonicalization version and is also ascending by UTF-8 byte value of the repository-relative paths.
3. The canonical representation of `spec/blueprint/README.md` replaces its one exact `lifecycle:` metadata line with `lifecycle: NONCANONICAL` and its one exact `declared_digest:` metadata line with `declared_digest: SELF_REFERENCE_EXCLUDED`, preserving LF. This keeps process lifecycle and the self-referential declaration out of the Digest while binding `revision_id`, canonicalization, algorithm, member declaration, and all other README content.
4. Every other member's canonical representation is its exact file bytes.
5. For each member, append to the canonical byte stream: its repository-relative path bytes, one NUL, the base-10 byte length of its canonical representation without leading zeroes, one NUL, then the canonical representation bytes.
6. Hash the resulting stream with SHA-256 and encode the result as lowercase hexadecimal prefixed by `sha256:`.
7. `AGENTS.md`, repository metadata, timestamps outside members, translations, and every undeclared file are non-members.

From an export root, the following command recomputes the Blueprint Digest without Git:

```sh
(
  canonical_member() {
    if [ "$1" = spec/blueprint/README.md ]; then
      LC_ALL=C awk '
        BEGIN { lifecycle_count=0; digest_count=0 }
        /^lifecycle: / { print "lifecycle: NONCANONICAL"; lifecycle_count++; next }
        /^declared_digest: / { print "declared_digest: SELF_REFERENCE_EXCLUDED"; digest_count++; next }
        { print }
        END { if (lifecycle_count != 1 || digest_count != 1) exit 2 }
      ' "$1"
    else
      LC_ALL=C dd if="$1" bs=65536 2>/dev/null
    fi
  }
  while IFS= read -r member; do
    bytes=$(canonical_member "$member" | LC_ALL=C wc -c | tr -d '[:space:]')
    printf '%s\0%s\0' "$member" "$bytes"
    canonical_member "$member"
  done <<'MEMBERS'
spec/blueprint/00_ARCHITECTURE_BASELINE.md
spec/blueprint/01_STABLE_KERNEL_AND_FACT_OWNERSHIP.md
spec/blueprint/DECISIONS.md
spec/blueprint/README.md
MEMBERS
) | openssl dgst -sha256
```

The hexadecimal output must match `declared_digest` after adding the `sha256:` prefix. Verification first rejects a missing member, CR byte, UTF-8 BOM, invalid UTF-8, or missing/surplus final LF. The verifier does not consult a branch, commit, tag, repository path, working tree, or Git object.

ADR Decision Revision identities and Digests are independently declared and verified in `DECISIONS.md`. Verify those first because their declarations are bytes inside the Blueprint member stream.

## Self-contained fixture contract

The BP00 consistency fixture has these required outcomes:

| Fixture | Expected result |
|---|---|
| Compute the stream twice from the same export | Both Digests equal the declared Digest. |
| Change one byte in any declared canonical member while retaining the old declaration | Recomputed Blueprint Digest mismatches. |
| Add, modify, then delete `spec/blueprint/nonmember-fixture.txt` | Every recomputation remains equal to the declared Digest. |
| Copy all declared members to a new directory with no `.git` | Revision identity is read from this file; the Digest and all member paths resolve and verify. |
| Change the `revision_id` while retaining the old Digest declaration | Recomputed Blueprint Digest mismatches. |
| Change the optional Git provenance associated outside the package | Identity, Digest, resolution, and applicability inputs remain unchanged. |

A Digest match proves only internal consistency between the package and its in-package declaration. It does not prove authenticity, repository provenance, acceptance, release authority, attestation, or supply-chain trust. A future authority may define a package-external trusted expected Digest, signature, or attestation, but that mechanism must remain separate from this core verifier.

## Authority and consumption boundary

The normative authority order is Blueprint, then Contract, then Application. This candidate defines architecture boundaries only. Contract may encode only an accepted Blueprint revision and its accepted ADR Decision Revisions. Application may consume only locked and validated upstream identities.

Repository plan status, local validation, review, and commits are not members of the Blueprint revision and are not platform Gate or Evidence facts. Git may record where these bytes came from, but removing `.git` loses no unique current architecture meaning.

Unknown identities, missing members, Digest mismatch, unknown canonicalization, unresolved ADR binding, missing applicability mapping, or a lifecycle other than the exact lifecycle required by a consumer must fail closed.
