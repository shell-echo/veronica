# Stable Kernel and Fact Ownership Delta

## Revision packaging facts

BP00 owns Blueprint revision packaging/evolution semantics: package membership, revision identity/Digest, base binding, effective-member composition, ADR lineage, Candidate AcceptanceRecord absence, accepted AcceptanceRecord binding, trusted tuple scope, discovery/resolution, precedence, supersession, and rollback. These are architecture facts, not Repository ProjectControl records.

Repository ProjectControl owns the execution plan, exact writable paths, local verification, candidate review coordination, and closeout record. Git may retain provenance for those activities but cannot identify a Blueprint revision, choose a package, decide precedence, authorize acceptance, or supply a required resolution input.

The Candidate verifier owns only deterministic consistency checking. It does not own revision authority, trust, acceptance, release policy, a registry, or a mutable resolver state.

## Ownership constraints

| Concern | Sole owner | Required boundary |
|---|---|---|
| Existing accepted BP00 package and tuple | `veronica-blueprint-kernel-v1-revision-0002` package and its external trust source | Immutable and independently verified; never inherited as an acceptance claim by another revision. |
| Candidate revision identity and effective content | BP00 revision package | One explicit Candidate plus one exact verified base; no implicit directory, history, or registry composition. |
| Candidate acceptance state | Candidate package absence of an AcceptanceRecord | No review, commit, plan state, or digest match substitutes for absence/presence semantics. |
| Accepted revision binding | Revision-scoped AcceptanceRecord | Binds one revision/Digest and complete effective ADR set exactly once and in order. |
| Authenticity/release trust | Package-external authority input | Selects exact authority, record identity, and expected record Digest per revision. |
| Discovery convenience | Future separately indexed owner | No registry/index, `current`, or `latest` artifact is authorized by this Candidate. |
| Consumer precedence and rollback | Explicit revision selector under accepted BP00 rules | Exact revision selection only; no silent fallback, automatic upgrade, or cross-package union. |

## Required failure behavior

The following conditions reject Candidate resolution or acceptance processing rather than falling back:

- an unspecified, missing, mismatched, or unverified base revision;
- a base-plus-delta cycle, duplicate effective path, duplicate ADR identity, missing member, undeclared member consumption, or mixed package source;
- a stale or inherited AcceptanceRecord, trusted tuple, or acceptance identity;
- an implicit discovery directory, mutable alias, filesystem scan, Git relation, or online registry;
- a resolver that cannot distinguish Candidate absence of a record from a malformed or duplicated record;
- an unrecognized representation, canonicalization, member role, lineage, or precedence input.

This delta does not define Contract artifacts, Application implementation, Module lifecycle, Gate/Evidence, platform maturity, BP01 execution/context semantics, BP02 capability/provider lifecycle, BP03 security/data governance, BP04 reliability, or BP05 Witness/freeze/Evaluation details.
