# Architecture Baseline Delta

## Revision package boundary

This normative delta member defines revision packaging and evolution semantics for `veronica-blueprint-kernel-v1-revision-0004`. Together with the explicitly selected, verified base package `veronica-blueprint-kernel-v1-revision-0002`, it defines one effective Blueprint content set. It does not define Contract, implementation, Gate/Evidence, or maturity.

An immutable revision package can coexist with later immutable revision packages. A directory location is only a package key within a self-contained export. It is not authority, discovery, precedence, lifecycle, or a mutable identity alias.

The physical representation is `base_plus_delta`. The exact base package and exact r4 package form one portable independently verifiable revision set. Effective content is the ordered composition declared in r4 metadata, not a directory union and not a copy of the base package:

```text
explicit r4 package selection
  + explicit verified base revision identity and Digest
  + declared inherited members from that base only
  + declared delta members from r4 only
  = one effective revision
```

No consumer may infer a base, follow Git history, search sibling directories, consume `current` or `latest`, merge packages, or substitute matching-looking bytes. Missing, conflicting, duplicate, stale, cyclic, malformed, or cross-package inputs fail closed.

An earlier revision remains immutable and independently verifiable. A later revision never overwrites, renames, moves, or rebinds earlier canonical members, ADR payloads, AcceptanceRecords, or trusted tuples. Rollback is explicit consumer selection of an earlier independently verified revision under an authorized policy; it is not deletion, mutable pointer movement, or history reconstruction.

## Lifecycle protocol boundary

Canonical integrity, acceptance integrity, and external trust remain distinct:

1. A verifier resolves exactly one declared revision set and recomputes its canonical and ADR Digests.
2. An AcceptanceRecord binds one exact revision/Digest and its complete effective ADR set in declaration order.
3. Package-external trusted input selects the authority, record identity, and expected record Digest for that exact revision.
4. Git, a package path, a mutable alias, local validation, Repository review, or a prior revision tuple cannot supply lifecycle authority.

The r2 AcceptanceRecord and trusted tuple bind only r2. They cannot bind r4. Any r4 protocol artifact uses a distinct revision-scoped binding and distinct package-external trusted input.

## Downstream boundary

BP01-BP05 consume only a precisely selected revision with complete verified integrity and applicable protocol inputs. They do not define package discovery, representation, base selection, lineage, rollback, acceptance scope, or trusted tuple scope. This delta does not change BP01's blocked boundary or begin downstream Blueprint work.
