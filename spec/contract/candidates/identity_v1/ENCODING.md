# CT01 exact local encoding

This is the unissued candidate encoding described by README.md, limited to source
F00.1 identity/reference primitives and synthetic fixture types. Nothing here grants
identity registration, permission, a production type, currentness or platform Gate.

## Identity bytes and shape

Version `veronica-contract-identity-cbor-v1`: one definite CBOR array of exactly three
or four definite text strings, per RFC 8949 shortest headers. In order they are
space, namespace_owner, local_identity, and revision when the explicit space input
is versioned. No tags, maps, byte strings, numbers, indefinite lengths, nesting,
nonminimal headers or trailing data. UTF-8 scalar strings must already be NFC;
reject rather than normalize. Case, whitespace and separators are preserved.
Empty strings are codec-representable; no domain empty/nonempty policy is invented.
An actual context must still supply a known space/owner and correct arity.

The adapter checks exact built-in list/string types and aggregate size before cbor2
encode; subclasses, tuples, recursive/custom objects never reach it. Decode first
checks only fixed array/text framing and length bounds. Only then a fresh cbor2
loads call with max_depth=2, strict UTF-8, allow_indefinite=False runs, followed by
identity validation and canonical re-encoding comparison. Built-in semantic tags
are unreachable; no hooks/callbacks are registered. General nested CBOR is unadmitted.

## Strict JSON and JCS

Files and transport are UTF-8 JSON. Reject BOM, malformed UTF-8/scalars, duplicate
keys before overwrite (including escaped duplicates), trailing data, nonfinite values
and Python-only types. No coercion/default insertion, trim, case folding or repair.
Use the admitted Draft 2020-12 validator with a fixed offline schema registry.
Unknown check names, remote/missing refs and format plugins are rejected.

RFC 8785 JCS supplies bytes: UTF-16 property order, prescribed escaping/numeric
serialization and original array order. Content strings are not NFC-normalized.
Programmatic finite float inputs are already IEEE-754 values and follow JCS numeric
vectors. Integer inputs must be between -(2^53-1) and 2^53-1. Raw decimal JSON tokens
are accepted only if their exact Decimal value equals the mature JCS output for
the converted float; a token requiring rounding/underflow rejects as number-precision.
Thus raw 333333333.33333329 rejects, while the corresponding explicitly supplied
IEEE float follows RFC 8785. This strict intake subset avoids silently losing
precision; it does not replace JCS or define future accounting quantity encodings.

Operational bounds are 65,536 bytes per JSON/CBOR input or output, JSON nesting depth
32 and a bounded primitive/text traversal budget. Exceeding these is resource
rejection, not a new domain length/depth restriction. A wider supported operational
profile requires review. The standard JSON parser sees only bounded input and any
parser recursion failure is resource rejection. No unbounded decoder allocation.

## Fixture-only context and typed payload

Context has exactly spaces, facts and retired. Each space has space, nonempty unique
owners and versioned boolean. These explicit finite inputs are an oracle, not an
online registry. Facts and retired tuples are unique and disjoint. References may
resolve an existing fact repeatedly; claiming any known or retired exact tuple
rejects. No mutation or real claim occurs. Duplicate tuples and equal bytes do not
create aliases or a migration decision.

The only content resolver is fixture.note.v1. Its exact hashed object is:

```json
{"encoding":"veronica-contract-payload-jcs-v1","identity":["fixture.note","fixture.owner","n","1"],"payload":{"tags":["a","b"],"text":"hello"},"target_type":"fixture.note.v1"}
```

The example is already JCS, whose SHA-256 is
`sha256:bfa8ba8f464fb419ede213c9fabe4f01018827c2903f0c2225a6c7e7966c7c36`.
All four top-level fields are required and closed. identity has the versioned
fixture.note space; its owner must be allowed by context. payload has exactly text
(string) and tags (strings in unique ascending UTF-8 byte order). Wrong tag order
rejects without sorting. These are synthetic fixture semantics only. Content NFC
is not assumed. The exact wrapper binds identity/revision/type/encoding and payload;
no self-Digest, result, acceptance, Git or arbitrary field is admitted.

FactVersionRef has exactly kind='FactVersionRef', target_type='fixture.note.v1',
identity and content_digest. The tuple's fourth component is the version: no separate
ambiguous version field. content_digest is lower-case sha256 plus 64 hex digits. The
exact tuple must resolve a known fixture.note payload with that recomputed Digest.
PlannedTargetRef has exactly kind='PlannedTargetRef', target_type and identity, with
no content_digest. Its tuple must be absent from facts and all retired claims. An
existing/planned substitution, unknown kind/type/space/owner or borrowed digest fails.
The fixture.instance ordinary space is exercised only for identity-context tests;
there is no ordinary-instance content resolver in this slice.

## Fixture envelope and errors

Every fixture file has fixture_format='ct01-fixtures-v1', context and a nonempty
cases array. Each case has id, check, source, input and expected. Source/check names
are closed in the schema and trace table. Raw CBOR is an explicit hex string; raw
JSON is an explicit string parsed by the strict adapter. Test inputs remain valid
fixture JSON even when they describe malformed transport. No case is silently skipped.

Successful expected values are exactly {outcome:'pass', value:<result>}; rejections
are exactly {outcome:'reject', layer:<layer>, code:<code>}. These are test assertions,
not a Contract error response API. Schema/parse success is separate from context
success. Runner disagreement or unknown exception fails the whole command.

| Layer | Codes | Meaning |
|---|---|---|
| parse | input-type, unicode, bom, duplicate-key, number-domain, number-precision, json, hex | Input cannot be safely interpreted in the strict transport profile. |
| shape | identity-tuple, string, json-type, schema, schema-identity, schema-closure, schema-reference, fixture-closure, unknown-check | Closed structure/dialect/type/explicit registry or checker requirement failed. |
| canonical | nfc, cbor-profile | Text or byte form violates the chosen identity representation. |
| semantic | unknown-space, unknown-owner, arity, identity-reuse, unresolved-fact, digest-mismatch, type-binding, set-order, context-duplicate, fixture-duplicate | Explicit fixture snapshot/type/uniqueness rule failed; no platform decision issued. |
| resource | size, depth | Validator operational budget exceeded; domain validity is not decided. |

Errors can fail at an earlier applicable layer; declared fixtures assert the exact
layer/code for their single intended defect. Positive outcomes are codec bytes,
shape-valid, fixture-valid/absent/existing/planned or a typed payload digest; none is
an authorization or production issuance result.
