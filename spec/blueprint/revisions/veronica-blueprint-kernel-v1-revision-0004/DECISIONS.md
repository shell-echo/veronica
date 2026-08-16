# BP00 Revision Packaging Decisions

The declaration and canonical payload below are the r4 delta ADR Decision Revision. The base package ADR set remains in its declared order. This file is lifecycle-neutral canonical content.

<!-- ADR-DECLARATIONS-START -->
| Decision Revision identity | Canonicalization | Declared Digest |
|---|---|---|
| `ADR-BP00-006-R2` | `veronica-adr-c14n-v2` | `sha256:9c96ca86d0b0e14295b891f53f1d293c31e0da44b067002fb297680ae5d3aeae` |
<!-- ADR-DECLARATIONS-END -->

<!-- ADR-CANONICAL-START:ADR-BP00-006-R2 -->
## ADR-BP00-006: Lifecycle-neutral Blueprint revision packaging and evolution

- Decision Revision identity: `ADR-BP00-006-R2`
- Owner: BP00 architecture authority

### Context

Revision packaging requires cumulative effective semantics without changing immutable earlier package bytes. A package also needs a lifecycle-neutral canonical boundary so that revision content, record protocol, and package-external trust do not compete to determine lifecycle authority.

### Decision

Adopt explicit revision-scoped package selection and `base_plus_delta` physical representation for r4.

1. Each Blueprint revision has an authority-issued opaque revision identity bound to its own canonical Digest. An exact revision selector identifies one package; a directory, Git commit, branch, tag, worktree, registry, `current`, or `latest` alias never does.
2. r4 declares one exact base: `veronica-blueprint-kernel-v1-revision-0002` at `sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`. Its portable independently verifiable revision set contains r2 and r4 with no online or Git dependency.
3. Effective members and ADRs are composed only by r4 metadata declarations. A resolver reads each inherited member and inherited ADR only from the verified r2 base, and each delta member and delta ADR only from r4. It rejects missing, duplicate, reordered, substituted, cyclic, ambiguous, or mixed-source input.
4. r2 remains immutable. r4 may reference but may not overwrite, move, delete, rebind, or repurpose r2 members, ADR payloads, AcceptanceRecord, or trusted tuple. The r2 protocol inputs do not bind r4.
5. Canonical content defines package identity and protocol boundaries but does not make a lifecycle determination. An AcceptanceRecord binds the exact revision/Digest and complete effective ADR set; package-external trusted input binds the exact authority, record identity, and expected record Digest. Neither is inferred from Git, Repository ProjectControl, a revision path, a prior record, or a prior tuple.
6. Consumer precedence is explicit selection of one exact revision. A consumer may roll back by selecting an earlier independently verified revision under authorized policy; it must not automatically fall back, auto-upgrade, merge packages, or move a mutable pointer.
7. There is no registry/index in r4. A discovery convenience requires a separately indexed BP00 revision that defines its authority, identity/Digest binding, update semantics, precedence, rollback, and failure behavior.

### Supersession

This Decision Revision supersedes `ADR-BP00-006-R1` for r4 lifecycle-neutral packaging terms. The R1 identity is a non-binding historical supersession reference only: its Digest, payload bytes, effective ADR binding, AcceptanceRecord binding, and trusted tuple do not enter r4.

### Alternatives and evidence

`cumulative_self_contained` copies every effective member into each revision. It simplifies single-directory consumption and offline transfer, but duplicates bytes and increases repeated-member maintenance.

`base_plus_delta` avoids copying unchanged members and makes lineage explicit. It increases consumer and availability complexity because the complete revision set carries and verifies every declared base. r4 selects it because r2 is an independently verifiable base, r4 changes only packaging/evolution semantics, and explicit two-package export fixtures demonstrate portability and fail-closed resolution.

### Required fixtures

| Case | Required result |
|---|---|
| r4 with the exact verified r2 base package | Resolve one effective revision and recompute all declared Digests without Git. |
| Missing, altered, wrong-identity, wrong-Digest, r3, or second base | Reject before r4 resolution. |
| Directory scan, `current`, `latest`, Git ancestry, or registry selects a package | Reject; those are not selectors. |
| A record or tuple crosses a revision boundary | Reject; protocol bindings are revision-scoped. |
| Effective member or ADR comes from an undeclared source, is duplicated, reordered, or missing | Reject; no union or fallback is permitted. |
| A consumer selects an earlier revision after a later one exists | Resolve only the selected revision; do not mutate or delete the later package. |
| r4 and exact r2 base export contain no `.git` | Resolve and verify the declared revision set. |

### Consequences

- r4 provides lifecycle-neutral revision content and a deterministic verifier.
- Record creation and package-external trusted input remain separate protocol actions.
- BP01 remains blocked until BP00R2 completes its separate downstream reconciliation.
- Future inheritance increases metadata and export/availability obligations; a consumer retains the full declared revision set rather than only a delta directory.
<!-- ADR-CANONICAL-END:ADR-BP00-006-R2 -->
