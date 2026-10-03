# Contract encoding and validation design

## Status, authority and decision boundary

CT00 planning decision; no schema, library, toolchain or Contract revision has been
introduced or accepted by this document. [The inventory](AUTHORITY_INVENTORY.md)
binds the exact accepted r26 input and obligations. Member 11 authorizes Contract
to choose byte encoding, schema layout, data types and framing; it does not authorize
new fact owners, lifecycle/grant rules, applicability or maturity order.

The selected design is JSON documents with JSON Schema Draft 2020-12 structural
validation; RFC 8785 JCS for **new Contract-owned JSON payloads**; and an RFC 8949
restricted deterministic CBOR profile for canonical identity tuples. A separate
semantic checker consumes exact explicitly supplied facts and policies. Live
currentness, trust and atomic effects remain with their authorities. No existing
Blueprint/ADR/AcceptanceRecord Digest is changed by these choices.

## Mature candidates and custom alternative

| Candidate | Fit for this problem | Limitation / decision |
|---|---|---|
| JSON + JSON Schema 2020-12 + JCS | Reviewable typed fixtures, closed composed branches, portable JSON payload Digest bytes. | JSON alone is not canonical or byte-length-framed identity. Schema cannot prove currentness, CAS, authority, effect absence or cleanup. Select for document shape and payload bytes with the separate identity profile below. |
| Deterministic CBOR (RFC 8949) | Standard definite-length binary representation fits the BP00 tuple without a new delimiter/parser language. | General CBOR admits alternatives that our profile must reject. Select only arrays of strings for identity bytes; no map ordering or floating-point ambiguity in that subset. |
| Protocol Buffers | Mature typed transport/code-generation candidate. | Official documentation explicitly distinguishes deterministic serialization from canonical serialization. Do not make protobuf output the normative identity/Digest input. A future transport adapter could map a selected Contract without introducing authority. |
| Custom JSON validator, delimiter format or canonical serializer | Could minimize initial dependency count. | No unmet generic representation need justifies recreating mature mechanisms. Reject a home-grown schema engine/JCS/CBOR implementation. Custom code is limited to Veronica field-to-tuple mapping, semantic invariants, strict adapters and deterministic fixtures. |

Specification facts were checked against primary sources: [JSON Schema 2020-12](https://json-schema.org/draft/2020-12),
[validation specification](https://json-schema.org/draft/2020-12/json-schema-validation),
[RFC 8785](https://www.rfc-editor.org/rfc/rfc8785.html),
[RFC 8949](https://www.rfc-editor.org/rfc/rfc8949.html) and
[Protocol Buffers canonicalization guidance](https://protobuf.dev/programming-guides/serialization-not-canonical/).
These sources justify encoding mechanisms only, never Veronica semantics. No
framework, state-machine engine, database, runtime or wire protocol is selected.

## Identity profile for the first candidate

Proposed encoding version: `veronica-contract-identity-cbor-v1`. The name identifies
this encoding design, not an issued ContractRevision or a new identity space.

1. Project a valid ordinary identity to `[space, namespace_owner, local_identity]`;
   a versioned identity has exactly one further string `revision`. Arity is selected
   by the source-authorized space definition, never by guessing from a value.
2. Encode as one definite-length CBOR array of definite-length UTF-8 text strings,
   using shortest length headers. Reject tags, maps, byte strings, numeric/null
   components, indefinite lengths, non-shortest encodings and trailing objects.
   This is a restricted use of RFC 8949, not a general CBOR extension.
3. The BP00 NFC/case/no-trim rules are checked before serialization and after decode.
   Reject non-NFC and invalid scalar/UTF-8 input; do not normalize it into a different
   identity. Punctuation, embedded separators and whitespace are preserved. No
   arbitrary UUID pattern or maximum length becomes identity semantics.
4. A mature admitted decoder is wrapped with bounded input handling, full-consumption
   and exact re-encoding comparison. The admitted implementation must reject unsafe
   allocation/depth before processing untrusted input; operational limits produce
   explicit resource-limit rejection, not a claim of semantic invalidity.
5. Syntax success is only canonical representation. A separate exact registry/owner
   input validates known space, owner, arity, non-reuse and reference admissibility.
   Ordinary instance identities do not acquire public registration requirements.
   A local fixture registry is an oracle input, not an authority service.

Illustrative codec-only vectors (letters are not registered Veronica identities):

| Tuple or bytes | Expected representation/result |
|---|---|
| `["s", "o", "x"]` | `836173616f6178` |
| `["s", "o", "x", "1"]` | `846173616f61786131` |
| `["s", "o", "é"]` | `836173616f62c3a9` (the last string is two UTF-8 bytes) |
| `["s", "o", "e\u0301"]` | Reject non-NFC; never silently become the preceding tuple. |
| `831801616f6178` | Reject: numeric component, not a text string. |
| `836173616f780178` | Reject: non-shortest text length for `x`. |
| `836173616f617800` | Reject: trailing data after the one identity. |
| `["s", "o:a", "b"]` versus `["s", "o", "a:b"]` | Different identities; separator concatenation must never collide. |

A reference adds a **closed discriminator and typed binding** around the identity;
it does not concatenate strings. FactVersionRef requires a resolving existing typed
fact/version and its own content Digest. PlannedTargetRef binds an expected-absent
target and must not resolve as an existing fact. The first slice can encode these
shapes but cannot make generic arbitrary dictionaries into fact subjects. Its
explicit test context names the allowed target types and exact content resolvers;
unknown type/branch or a borrowed Digest fails closed. Actual domain alternatives
are added only with their owning inventory group's complete machine definition.

## JSON shape and canonical payload profile

Use `$schema` for the exact 2020-12 dialect, immutable schema identifiers, required
fields, explicit discriminators and `oneOf` branches with closed properties. Close
composed objects with the appropriate `unevaluatedProperties` rule; no schema
extension point is implied by an implementation language dictionary. Keep open
**governed vocabularies** as authority-validated references, including DataClassRef
and interpretation modes. Do not turn the eight currently named modes into the
only permitted future authority-issued values. Conversely, GateSubject, Gate
catalog and source-closed outcome sets stay closed.

Strict parsing rejects duplicate keys before they can be overwritten, malformed
UTF-8, invalid Unicode scalars, BOM and non-JSON values such as NaN/Infinity. It
performs no coercion, trimming, default insertion or object reordering of semantic
sequences. JSON whitespace is transport-only; canonical JSON bytes come from JCS.
Identity string NFC requirements are validated separately; ordinary content strings
are preserved, including non-NFC text where their own domain permits it.

JCS preserves Unicode strings and sorts object properties using UTF-16 code-unit
order; a generic `json.dumps(sort_keys=True)` is not a substitute. JCS uses the
JSON/IEEE-754 number model. Exact accounting quantities, large counters and precision-
sensitive values therefore need domain-specific decimal-string encodings plus exact
unit/precision predicates, not binary floating-point coercion. This is a future
F04 encoding task; CT01 introduces no quantity, timestamp or lifecycle default.
Arrays retain their source-defined order. Set ordering/uniqueness is defined by the
owning Contract type; repeated or wrongly ordered entries reject, not auto-repair.

For a new Contract-owned payload the intended Digest is lower-case `sha256:` plus
64 hex digits over a JCS object containing the exact encoding version, target type,
identity/revision and typed payload. A later concrete type must specify its exact
field closure and exclusions before it has a resolver. A subject never contains
its own future Digest/result/acceptance as an ordinary hashed field. No catch-all
hash function can validate an unknown GateSubject. The Contract package's member
manifest and integrity rules are a later bounded delivery; CT01 does not issue one.

## Validation layering and result honesty

| Layer | Inputs and check | What success means |
|---|---|---|
| Parse/shape | Exact admitted parser/schema dialect, closed offline schema closure, raw bytes and typed instance. | Syntactic membership only. `format` is not relied on for authority; explicitly required checks are enumerated and unknown checker names reject. |
| Canonical encoding | Strict identity profile/JCS bytes, exact encoding version and independent known vectors. | Canonical bytes for that known type, not a real registered identity or trusted issuer. |
| Pure semantic conformance | Exact local fixture registry/facts, current-head snapshot, policy, typed references and source-bound invariants. | Correct deterministic decision for supplied inputs. Missing required inputs stays rejected/unresolved as the owner defines. |
| Runtime authority/evidence | Current authenticated owners, permissions, validity, CAS/fencing, authorized observations and cleanup. | Only the owning runtime/Gate may establish this. Static fixtures and unit tests cannot issue it. |

Python jsonschema's [validator documentation](https://python-jsonschema.readthedocs.io/en/stable/validate/)
explains that format checking is optional and unknown formats can be accepted by a
generic FormatChecker. Our adapter must explicitly enumerate its checks. Pin schema
references to a supplied immutable local registry, disable network retrieval, reject
missing/unknown references and validate the meta-schema itself. Compilation must not
silently fetch a newer schema or reinterpret Python-specific types as JSON types.

## Tooling and dependency admission

Standards revisions are selected; **implementation versions are not admitted**.
Candidate tools are Python `jsonschema` for structural validation,
[`cbor2`](https://cbor2.readthedocs.io/en/latest/) for identity encoding, and an RFC 8785
implementation for JCS. Compare the selected JCS implementation against an independent
standard vector set and other maintained implementations before admission. The
observed host Python 3.9.6 is only the existing document-check interpreter; it is
not an approved Contract toolchain and must not force adoption of unsupported tools.

The next plan starts with a concrete dependency-admission phase. Before acquiring
or executing packages/source, record the exact interpreter/distribution/platform,
package and transitive versions, immutable source/artifact URLs and SHA-256 values,
license/notice obligations, upstream security/advisory review and date, supported
runtime range, build/provenance evidence, parser resource/extension behavior,
network policy, upgrade/mixed-version/rollback and removal strategy. Resolve every
required item; unknown integrity, license or security does not become accepted.
Lock the **entire selected closure**, not just three top-level package names.

No package has been installed by CT00, and no claim of security approval is made.
If an admitted tool cannot enforce the restricted format without unsafe parsing,
compare another mature implementation; do not silently replace the standard or
write a generic serializer. A task-local environment must stay inside the repository
and avoid changing the system interpreter. Full tool tests wait for this admission.

## Fixture and portability design

A fixture has a distinct fixture identity, exact schema/semantic source references,
raw input where parse rejection is tested, explicit immutable context, expected
validation layer/outcome and expected canonical hex/Digest where applicable.
Execution identity is separate and never generated by rewriting the fixture.
Positive and negative cases include the source's full branches; each negative
asserts the specific rejection boundary, not just a nonzero shell exit.

Include independent bytes for Unicode, delimiter collisions, wrong arity/type,
non-shortest CBOR/trailing data, duplicate JSON keys, UTF-16 key ordering, safe-number
edges and loss of decimal precision, schema branch extras/missing fields, unknown
registry/resolver, mismatched reference Digest and planned/existing substitution.
Do not compute expected bytes by calling the same serializer under test. Test offline
schema resolution and a no-Git relocated export containing only declared local inputs.
Formatting/lint/unit checks do not become GateResult/EvidenceBundle by their names.

## Deviation and remaining risk

Two standard representations add adapter and cross-language test cost, but avoid
inventing identity framing or treating JSON serialization as inherently canonical.
A single CBOR representation for all payloads remains an alternative if later
measured integration constraints justify a separately reviewed encoding change;
no emitted identity may then be rebound. This planning choice has only manual
vectors and source-grounded reasoning so far. Tool admission, independent library
vectors, full schemas/domain predicates, runtime conformance and Gate evidence are
still unimplemented. [CT01](CONTRACT_DELIVERY.md) makes those boundaries explicit.
