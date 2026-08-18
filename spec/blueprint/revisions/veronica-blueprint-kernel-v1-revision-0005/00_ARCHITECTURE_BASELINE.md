# Architecture Baseline Delta

## Recursive revision resolution

This normative delta defines recursive `base_plus_delta` BlueprintRevision
resolution. It composes `veronica-blueprint-kernel-v1-revision-0005` from one
explicitly selected package and an explicitly supplied dependency closure. It
defines neither Contract artifacts, implementation, Gate/Evidence, nor
platform maturity.

The r5 direct verified base is
`veronica-blueprint-kernel-v1-revision-0002` at
`sha256:458414b23b3b45db7410a66194f9d1025471e2d17a0e4ff577e92e2f9a396e06`.
Its four effective members and five R2 Decision Revisions are inherited in
their verified order. r3 is outside the direct-base, dependency, member,
effective-ADR, record, and tuple inputs for r5.

Each recursive successor declares its direct base and a complete ordered
dependency closure from the bootstrap base to that direct base. The resolver
recursively verifies every supplied dependency package and requires the
actual closure, representation, identities, Digests, member origins, and
effective order to match declarations exactly. Missing, extra, partial,
duplicate, conflicting, cyclic, substituted, or implicitly discovered input
fails closed.

`veronica-blueprint-revision-c14n-v2` binds the declared dependency closure,
historical-authority closure, final effective member paths and origins,
canonical bytes, and final ordered effective ADR bindings. It is distinct
from, and does not alter, `veronica-blueprint-revision-c14n-v1`. A future
successor may use an already resolved recursive package as its direct base
only through that package's exact identity, Digest, declared closure, and
explicit verified transport inputs.

## Historical authority and ADR replacement

r5 resolves `ADR-BP00-006-R3` as an explicit replacement for the separately
verified r4 `ADR-BP00-006-R2`. The r4 package is a historical-authority input
only. It proves the identity and Digest of the replacement target through its
own record and package-external trusted tuple; it is not an r5 direct base,
dependency ancestor, member source, effective ADR input, or r5 acceptance
input. The explicit r2 dependency tuple is also passed by name to r4's strict
verifier as its base-trust input; that dual transport role neither infers nor
adds r4 to r5 dependency inheritance.

Replacement is explicit data, never an inference from a name, revision suffix,
directory order, Git ancestry, `current`, `latest`, or lexical family. A
replacement target must be legal in either the inherited effective set or the
separately verified historical-authority closure. Each replacement has one
target, each target has at most one replacement, and replacement graphs are
acyclic. An inherited replacement occupies the target position; a historical
target is not already effective and its replacement remains in declared delta
order. Unaffected inherited order is preserved.

The r5 final effective ADR set is exactly `ADR-BP00-001-R2` through
`ADR-BP00-005-R2`, followed by `ADR-BP00-006-R3`. The historical R2-006
identity is not a final effective binding. A missing target, duplicate or
conflicting replacement, cycle, implicit substitution, obsolete/current mixed
set, reordered unaffected input, or final record binding containing a
superseded identity fails closed.

## Transport and rollback boundary

Package selection is explicit. A package-map entry supplies a logical revision
identity, expected Digest, and a non-symlink export-root locator. A canonical
member path maps only by stripping the verified origin package's declared
canonical prefix and appending the remaining package-local path to that
explicit locator. No path normalization, traversal, scan, sibling lookup,
registry, mutable alias, fallback, or Git relation is permitted.

An export can contain a selected dependency closure and a separately labelled
historical-authority closure. The same physical bytes may serve explicit
logical roles only when every role has its own complete tuple. A consumer rolls
back only by explicitly selecting an independently verified earlier revision;
it does not move pointers, reconstruct history, or auto-downgrade.
