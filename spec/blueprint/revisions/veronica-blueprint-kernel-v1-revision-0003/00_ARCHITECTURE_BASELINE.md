# Architecture Baseline Delta

## Revision content and authority

This is a normative delta member of `veronica-blueprint-kernel-v1-revision-0003`. Together with the explicitly selected, verified base package `veronica-blueprint-kernel-v1-revision-0002`, it defines the Candidate revision's effective Blueprint content. It does not assert lifecycle status, acceptance, Contract, implementation design, Gate result, or maturity.

## Revision packaging and evolution boundary

An immutable accepted Blueprint package and a later Candidate or accepted revision may coexist. A package's directory location is only a package key within its self-contained export. It is not authority, discovery, acceptance, precedence, or a mutable identity alias.

For this Candidate, the selected physical representation is `base_plus_delta`. The exact base package and exact Candidate package together form one portable independently verifiable revision set. The Candidate's effective content is the ordered composition declared in its metadata, not a directory union and not a copy of the base package:

```text
explicit Candidate package selection
  + explicit verified base revision identity and Digest
  + declared inherited members from that base only
  + declared delta members from this Candidate only
  = one effective Candidate revision
```

No component may infer a base, follow Git history, search sibling directories, consume `current` or `latest`, merge multiple Candidates, or substitute matching-looking bytes. Missing, conflicting, duplicate, stale, cyclic, malformed, or cross-package inputs fail closed.

An accepted revision remains immutable and independently verifiable. A later revision never overwrites, renames, moves, or rebinds earlier canonical members, ADR payloads, AcceptanceRecord, or trusted tuple. Rollback is explicit consumer selection of an earlier independently verified accepted revision; it is not deletion, mutable pointer movement, or history reconstruction.

## Authority and lifecycle boundary

Canonical integrity, acceptance integrity, and external trust remain distinct:

1. A verifier resolves exactly one declared revision set and recomputes its canonical and ADR Digests.
2. Candidate state is represented only by the absence of an AcceptanceRecord at its exact revision-scoped path.
3. Acceptance is represented only by one immutable record that binds one exact revision/Digest and its complete effective ADR set in declaration order.
4. External trusted input selects the acceptance authority, record identity, and expected record Digest for that exact revision. It is package-external and cannot be inferred from Git, a package path, a `current` alias, or a prior revision's tuple.

The existing `veronica-blueprint-kernel-v1-revision-0002` AcceptanceRecord and trusted tuple remain applicable only to that exact base revision. They never authorize this Candidate. The planned D AcceptanceRecord, if separately authorized after review, must be new and revision-scoped.

## Downstream boundary

BP01-BP05 consume only a precisely accepted cumulative effective Blueprint revision and its applicable ADR identities/Digests. They do not define package discovery, representation, base selection, lineage, rollback, acceptance scope, or trusted tuple scope. Until a future revision is accepted and BP01 separately completes its blocked-to-ready reconciliation, BP01 remains blocked and no downstream Blueprint work begins.
