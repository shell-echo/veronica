# Stable Kernel and Fact Ownership Delta

## Revision packaging facts

BP00 owns Blueprint revision packaging and evolution semantics: package membership, revision identity/Digest, base binding, effective-member composition, ADR lineage, AcceptanceRecord protocol binding, trusted tuple scope, discovery/resolution, precedence, supersession, and rollback. These are architecture facts, not Repository ProjectControl records.

Repository ProjectControl owns the execution plan, exact writable paths, local verification, review coordination, and closeout records. Git may retain provenance for those activities but cannot identify a Blueprint revision, choose a package, decide precedence, authorize acceptance, or supply a required resolution input.

The r4 verifier owns deterministic consistency checking only. It does not own revision authority, trust, release policy, a registry, or mutable resolver state.

## Ownership constraints

| Concern | Sole owner | Required boundary |
|---|---|---|
| r2 package and external trust source | `veronica-blueprint-kernel-v1-revision-0002` package and its protocol inputs | Immutable and independently verified; never inherited as an r4 protocol claim. |
| r4 identity and effective content | r4 revision package | One explicit r4 package plus one exact verified r2 base; no implicit directory, history, or registry composition. |
| Acceptance binding | Revision-scoped AcceptanceRecord | Binds one revision/Digest and complete effective ADR set exactly once and in order. |
| Authenticity and release trust | Package-external authority input | Selects exact authority, record identity, and expected record Digest per revision. |
| Discovery convenience | Future separately indexed owner | No registry/index, `current`, or `latest` artifact is authorized by r4. |
| Consumer precedence and rollback | Explicit revision selector under BP00 rules | Exact revision selection only; no silent fallback, automatic upgrade, or cross-package union. |

## Required failure behavior

The following conditions reject resolution or protocol processing rather than falling back:

- an unspecified, missing, mismatched, or unverified r2 base revision;
- a base-plus-delta cycle, duplicate effective path, duplicate ADR identity, missing member, undeclared member consumption, or mixed package source;
- a stale or inherited AcceptanceRecord, trusted tuple, or record identity;
- an implicit discovery directory, mutable alias, filesystem scan, Git relation, or online registry;
- a resolver that cannot validate the nonmember protocol boundary independently from canonical content;
- an unrecognized representation, canonicalization, member role, lineage, or precedence input.

This delta does not define Contract artifacts, Application implementation, Module lifecycle, Gate/Evidence, platform maturity, BP01 execution/context semantics, BP02 capability/provider lifecycle, BP03 security/data governance, BP04 reliability, or BP05 Witness/freeze/Evaluation details.
