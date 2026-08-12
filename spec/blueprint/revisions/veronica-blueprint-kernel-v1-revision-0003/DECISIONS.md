# BP00 Revision Packaging Decisions

The declarations and canonical payload below are delta ADR Decision Revisions for `veronica-blueprint-kernel-v1-revision-0003`. The base package ADR set remains inherited in its declared order. This Candidate has no lifecycle status in canonical content.

<!-- ADR-DECLARATIONS-START -->
| Decision Revision identity | Canonicalization | Declared Digest |
|---|---|---|
| `ADR-BP00-006-R1` | `veronica-adr-c14n-v2` | `sha256:f163a30ae2c4dfee656392e27c570bb1c800f27c484c21673fa7284b0e54cd08` |
<!-- ADR-DECLARATIONS-END -->

<!-- ADR-CANONICAL-START:ADR-BP00-006-R1 -->
## ADR-BP00-006: Explicit Blueprint revision packaging and evolution

- Decision Revision identity: `ADR-BP00-006-R1`
- Owner: BP00 architecture authority

### Context

The accepted BP00 package is self-contained and immutable. Later Blueprint slices require cumulative effective semantics, but overwriting its canonical members would invalidate its accepted binding, while implicit repository-history or directory discovery would make portability, authority, precedence, and rollback ambiguous.

### Decision

Adopt explicit revision-scoped package selection and `base_plus_delta` physical representation for this revision.

1. Each Blueprint revision has an authority-issued opaque revision identity bound to its own canonical Digest. An exact revision selector identifies one package; a directory, Git commit, branch, tag, worktree, registry, `current`, or `latest` alias never does.
2. `veronica-blueprint-kernel-v1-revision-0003` declares one exact base: `veronica-blueprint-kernel-v1-revision-0002` at `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`. Its complete portable independently verifiable revision set contains both packages and no online or Git dependency.
3. Effective members and ADRs are composed only by the explicit metadata declarations. A verifier reads each inherited member and inherited ADR only from the verified base, and each delta member and delta ADR only from the selected revision. It rejects missing, duplicate, reordered, substituted, cyclic, ambiguous, or mixed-source input.
4. The accepted base package remains immutable. A later package may reference but may not overwrite, move, delete, rebind, or repurpose its members, ADR payloads, AcceptanceRecord, or trusted tuple.
5. Candidate state means no AcceptanceRecord at the exact revision-scoped path. The Candidate must not carry an old record or tuple. Acceptance requires a new immutable revision-scoped record binding this revision/Digest and the complete effective ADR set, plus new package-external trusted input for that record.
6. Consumer precedence is explicit selection of one exact accepted revision. A consumer may roll back by selecting an earlier independently verified accepted revision under its authorized policy; it must not automatically fall back, auto-upgrade, merge packages, or move a mutable pointer.
7. There is no registry/index in this revision. A future discovery convenience requires a separately indexed BP00 revision that defines its authority, identity/Digest binding, update semantics, precedence, rollback, and failure behavior.

### Alternatives and evidence

`cumulative_self_contained` would copy every effective member into each revision. It simplifies single-directory consumption and offline transfer, but duplicates bytes and creates a repeated-member maintenance cost that grows with each BP slice.

`base_plus_delta` avoids copying unchanged members and makes lineage explicit. It increases consumer and availability complexity because the complete revision set must carry and verify every declared base. This Candidate chooses it because the existing BP00 package already provides a self-contained verified base, the currently authorized change is limited to revision-evolution semantics, and explicit two-package export fixtures can demonstrate portability and fail-closed resolution before acceptance.

This choice is revision-scoped. A future revision may choose a different representation only through its own evidence-led BP00 decision; it cannot change this revision's representation or silently reinterpret its Digest.

### Required fixtures

| Case | Required result |
|---|---|
| Candidate with the exact verified base package | Resolve one effective revision and recompute all declared Digests without Git. |
| Missing, altered, wrong-identity, wrong-Digest, or second base | Reject before Candidate resolution. |
| Directory scan, `current`, `latest`, Git ancestry, or registry selects a package | Reject; those are not selectors. |
| Candidate adds a base AcceptanceRecord or tuple | Reject; Candidate has no acceptance claim. |
| Effective member or ADR comes from an undeclared source, is duplicated, reordered, or missing | Reject; no union or fallback is permitted. |
| A consumer selects an earlier accepted revision after a later one exists | Resolve only that selected revision; do not mutate or delete the later package. |
| Candidate package and exact base export contain no `.git` | Resolve and verify the declared revision set. |

### Consequences

- B1 produces a Candidate-only revision package and verifier, not an accepted package.
- D remains separately authorized and must create the new acceptance record/trusted tuple binding only after independent review.
- BP01 remains blocked until BP00R1 closeout and a separate downstream reconciliation.
- Future inheritance increases manifest-like metadata and export/availability obligations; a consumer must retain the entire declared revision set rather than only a delta directory.
<!-- ADR-CANONICAL-END:ADR-BP00-006-R1 -->
