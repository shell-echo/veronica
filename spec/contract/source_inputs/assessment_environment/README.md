# Environment declaration and source-read interface (unissued)

This B19 interface checks untrusted Environment declaration/query/read candidates.
It resolves canonical declaration bytes and derives every direct reference explicitly
present. It is not a source issuer, current reader, authenticator or published Contract.
See the [current plan](../../../../plans/CT152_ENVIRONMENT_DECLARATION_CLOSURE.md)
and [source obligations](../../../../plans/contract_foundation/SOURCE_INPUTS.md).
source_binding.json retains the exact accepted r29 input and admitted generic code;
older candidate meanings are not architectural input.

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/source_inputs/assessment_environment/run.py
```

The offline launcher checks admitted runtime/wheel bytes before and after the
related tests and consumes complete accepted r29. A relocated no-Git source export
uses --tool-root for the separately admitted original tools/contract. No install,
network retrieval, source service, physical test, Witness or Gate runs. Synthetic
candidates include explicit gaps and deliberately unproved source-role mappings;
they are not valid physical Environment evidence.

## Canonical declaration candidate

Declaration has encoding, fixed EnvironmentRevision type/ENV authority, canonical
version identity, purpose, principal scope, claims and exact source_cuts. Nineteen
required groups cover member11's platform/toolchain/build/dependencies/components,
applicable configuration/activation, isolation/network/file/data policies,
resource limits/classes, topology/failure domains, clock/observation interfaces,
operational owner and validity. Shared identity/reference/description/static
validity carriers bind source refs. Required unknown values use explicit gaps,
never missing fields, defaults or empty-as-N/A repair. Wider scope and positive
applicability profiles are not supplied by this finite codec.

The candidate contains no own Digest/current head/future result. Its fixed type
and closed shape/UTF-8/NFC are verified before canonical RFC8785 bytes and SHA-256.
declaration_ref(raw) identifies these bytes, not issuance/authenticity. Any claim
or cut change changes this reference. Arbitrary dictionaries, Git/host labels,
raw Credential and self-result fields cannot replace original content/identity.

declared_sources(raw) derives the complete direct declared union from every
support base and reference value. Shared exact versions are one root entry;
conflicting Digest/authority for one canonical version identity rejects. Original
sequences are ordered/unique, never sorted or silently repaired. Each derived
reference has exactly one source_cuts entry containing all ordered unique cut
descriptions; missing/extra/duplicate/rebound entries reject. Distinct immutable
versions do not acquire a universal current head.

An all-gap declaration can have an empty known source set and explicit empty
query/read sequences; it remains unresolved and never waives real requirements.
Clearing both sequences against a nonempty declaration is blocked, rather than
requiring a fabricated source just to encode an unknown state.

SourceReferenceCandidate and cut descriptions are unverified metadata, not
admitted fact types/issuers or typed cut proof. Their closed identity alternatives
preserve both versioned references and immutable append observations without a
revision; nothing synthesizes a revision/current slot. Environment and admission
refs retain their separate required version identities. Declaration, Query and
Read carry the same candidate forms and at most 64 direct sources. Unsupported
types retain either identity form; the five known source types require their exact
original owner and version identity in all three carriers. Malformed known types
reject structurally rather than falling back to unsupported candidates. Unsupported
BP02/BP03/BP04 refs remain present, never filtered to five selected semantic source
codecs. Missing cut encoding/locator is explicit null. A name
does not select a verifier: no original-source cut codec is admitted here, so
missing or claimed cut encodings remain unresolved. A fresh current-read locator
is not blindly equated to the immutable declaration's original cut.

## Query, read and assessment

Query selects an existing EnvironmentRef, exact scope/purpose, correlation ID,
phase and required_sources. Admission does not pre-store a future admission or
execution fact; execution requires the existing BP02 MinimumTestAdmission reference
and its same environment. Witness and non-Witness tests use the same rule. Actual
admission authenticity/currentness and other execution inputs remain unproved.

ReadCandidate binds the full query Digest, original ENV issuer label,
environment/scope/purpose, reported disposition/head and source reports. Changed
phase/correlation/input changes that Digest; matching old replies does not prove
freshness. Only reported_usable requires nonempty cut_token; the other three
statuses can explicitly lack it. No token supplies proof.

assess(query_bytes, read_bytes=None, *, declaration_raw=None) requires the exact
declaration candidate, matches its derived Ref/scope/purpose and source union,
then checks all request/read bindings before testing semantic source-codec support.
Query and Read cannot jointly omit even an unsupported declared source; known
set omissions are blocked first. Missing declaration/read, declaration gaps, unsupported source
mapping or unavailable typed cuts remain unresolved. Known mismatches or reported
invalidation block condition matching. Malformed wire rejects locally, not as a
GateResult. There is no legacy conditional-match path bypassing the declaration.

Every ContractCheck is unverified_source_candidate with explicit unproved
obligations and no authenticated/current/permission/Gate success flag. Only the
fixed owned schema validator is compiled/cached; declaration/query/read/source,
currentness, authorization and cut results are never cached.

## Remaining proof obligations

Canonical integrity and declared-set equality cannot prove an honest declaration,
actual required/transitive closure or legitimate field/source-role mapping.
Original issuer/namespace/lineage, complete source semantics, each original owner's
typed content/cut/current invalidation and lawful handling/authorization must still
be proved. ENV owns only its declaration/head. Validity syntax/order is not a
trusted clock or currentness/expiry assessment.

Old r27 environment_v1 remains read-only migration material. C4 chooses the unique
current implementation/consumer; C5 issues complete machine content. This adds no
candidate inventory entry, owner, service, dependency, storage/CAS system, platform
Gate or maturity acceptance.
