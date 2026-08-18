# BP00 Recursive Revision Resolution Decisions

This file declares only the r5 delta Decision Revision. The r2 effective set
is supplied by the verified direct base; r4/R2 is verified only through the
separate historical-authority closure and is not copied here.

<!-- ADR-DECLARATIONS-START -->
| Decision Revision identity | Canonicalization | Declared Digest |
|---|---|---|
| `ADR-BP00-006-R3` | `veronica-adr-c14n-v2` | `sha256:99cc1bcf9e2cc01b7a06ef4d6ad686f87936d71eaf568032298c7855375a4d9f` |
<!-- ADR-DECLARATIONS-END -->

<!-- ADR-CANONICAL-START:ADR-BP00-006-R3 -->
## ADR-BP00-006: Recursive Blueprint revision resolution and explicit ADR replacement

- Decision Revision identity: `ADR-BP00-006-R3`
- Owner: BP00 architecture authority

### Context

The r4 package fixes a two-package r2 plus r4 resolution. It does not define a
recursive successor's dependency closure, origin-preserving effective member
set, portable transport mapping, or an independently verified historical ADR
replacement target.

### Decision

Adopt `veronica-blueprint-revision-c14n-v2` and the raw-byte
`veronica-blueprint-revision-metadata-v2` grammar for recursive
`base_plus_delta` resolution.

1. A selected successor declares one direct verified base and its complete
   ordered dependency closure. Resolution is explicit and recursive: every
   dependency identity, Digest, representation, declared closure, effective
   member sequence, effective ADR sequence, record, and trusted tuple must be
   supplied and verified. Git, directories, registries, aliases, scans, and
   fallback never select or complete input.
2. Effective members preserve their origin revision. The resolver verifies
   inherited members against the direct base's complete effective sequence,
   applies only explicit member replacements in target position, and appends
   only declared current-revision delta members. Canonical paths map to
   supplied export roots only through the declared canonical package prefix.
3. An inherited ADR is replaced only by an explicit replacement declaration
   naming its exact target identity and Digest. A target outside the inherited
   effective set is legal only when a separately supplied historical-authority
   closure proves it through that revision's strict record and package-external
   trusted tuple verification. Historical authority does not become inheritance
   or successor trust.
4. Replacements are one-to-one, deterministic, and acyclic. They reject
   missing, duplicate, conflicting, implicit, reordered, obsolete/current
   mixed, or simultaneous old-and-replacement effective bindings. The final
   record and downstream authoritative input bind only the final complete
   ordered effective ADR set.
5. A recursive revision remains lifecycle-neutral canonical content. Its
   noncanonical verifier proves deterministic consistency from explicit
   portable inputs and cannot issue a record, trusted tuple, selection,
   lifecycle result, Contract, Gate/Evidence, or maturity conclusion.

### Supersession

`ADR-BP00-006-R3` explicitly replaces `ADR-BP00-006-R2` at
`sha256:9c96ca86d0b0e14295b891f53f1d293c31e0da44b067002fb297680ae5d3aeae`
through the r4 historical-authority closure. The R2 payload and identity are
not copied into the r5 delta or final effective ADR set.

### Alternatives and evidence

Copying every inherited member into each successor reduces resolver inputs but
duplicates immutable bytes and weakens origin verification. A mutable registry
or latest-version selector makes rollback and portability depend on discovery.
Implicit ADR-family replacement makes a digest-valid package semantically
ambiguous. Explicit closures, origins, and replacements retain a deterministic
export-only proof at the cost of stricter inputs and larger fixture coverage.

### Required fixtures

| Case | Required result |
|---|---|
| r5 with explicit r2 dependency and r4 historical authority closures | Resolve the exact final members and R2-001 through R2-005 plus R3 without Git. |
| A future recursive direct base | Preserve every inherited member origin and complete closure explicitly. |
| Relocated package roots in a no-Git export | Resolve only declared prefix-to-root mappings. |
| Missing or extra closure, malformed metadata, bad origin, path escape, or discovery input | Reject before content resolution. |
| Missing, duplicate, conflicting, cyclic, implicit, or reordered ADR replacement | Reject; no substituted final effective set exists. |
| Historical r4 record or tuple mismatch, or an R2-006 binding in a later record | Reject; historical authority cannot become successor lifecycle input. |
| Explicit selection of an earlier independently verified revision | Resolve only that selection without mutation or automatic downgrade. |

### Consequences

- Recursive successor resolution has one explicit, portable, fail-closed
  protocol boundary.
- r4 proves only the legality of the R2 replacement target for this revision.
- Consumers bind the replacement-completed final effective ADR sequence, not
  a historical or inferred set.
- New recursive revisions must carry exact closure, origin, replacement,
  record, and trusted-input verification rather than relying on repository
  convenience.
<!-- ADR-CANONICAL-END:ADR-BP00-006-R3 -->
