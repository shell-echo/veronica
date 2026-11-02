# Commissioning mandate declared-content candidate

Unissued, adapter-private C3 content codec under the complete accepted r34 package.
[CT216](../../../../plans/CT216_COMMISSIONING_MANDATE_INPUT.md) limits this component;
[the input assessment](../../../../plans/contract_foundation/COMMISSIONING_MANDATE_INPUT.md)
separates the original inputs that remain missing. This is no public bootstrap API,
wire-protocol selection, Kernel type, source-authentication service or authorization
decision. No seed writer, claim store, network listener or real source is connected.

```sh
tools/contract/artifacts/runtime/python/bin/python3.13 -I -S -B spec/contract/source_inputs/commissioning_mandate/run.py
```

The launcher pins the full r34 revision/Digest and independent acceptance authority,
record identity/Digest in [source_binding.json](source_binding.json) and run.py. It
checks the original admitted runtime/wheels and accepted package before and after
tests. `--tool-root` permits a source export using separately admitted original tool
artifacts. Only generic checked loading, CT01 bounded JSON/JCS/Schema functions and
the original bootstrap's tool-byte verification are reused. No r26/r31 domain model,
old Blueprint, installation, new dependency or native provider is consumed.

## Closed private content

[mandate.schema.json](mandate.schema.json) defines `Mandate` and `Expectation` with
all fields required and all objects closed. `encode(kind, value)` and
`decode(kind, raw)` accept only the finite profile. Payloads are at most 65,536 bytes;
the existing parser bounds depth/numeric values and rejects duplicate keys and
invalid UTF-8. Text is NFC and case-sensitive, with no trimming or coercion. The
private selectors reject controls, empty/edge-whitespace values, `*`, `latest` and
`current`. Canonical JCS bytes must round-trip exactly. Arrays are ordered, unique,
nonempty and limited to 16; text components are at most 256 characters. These are
this finite candidate's limits, not general future platform compatibility rules.

A mandate has fixed encoding `veronica-commissioning-mandate-content-jcs-v1` and a
complete `binding` containing:

- `mandate_identity` and `issuer` authority/designation/principal/verifier;
- `installation`, `state_allocation`, `environment`, both exact `owners` boundaries,
  and the selected r34 `blueprint` revision/Digest;
- `initial_actor` in the existing `veronica_service_actor` branch, with declared
  identity, original namespace provenance and authentication-source references;
- `sources` with original source/material references and each exact scope;
- `initial_policy` planned reference and exact action/scope pairs;
- `disclosures` binding source, recipient and representation for `input` read,
  `handoff` read and `audit_metadata` append, with each phase explicitly present;
- `validity`, original `revocation_inputs`, one `claim`/custody/idempotency and its
  two named owner substeps, and both `seed_payloads` Digests.

References carry an explicitly declared four-part identity and Digest. Identity
syntax is not registration, issuer authentication, non-recycling or currentness.
Repeated references to the same declared identity cannot bind different Digests.
Mandate namespace-owner declaration must equal its declared issuer; the two writer
role labels stay Lineage/BP03. Actual actor/policy namespaces remain explicit and
must match the independent expectation; no role label is invented as their registry
allocation. Namespace provenance/eligibility still require original proof. Source
references are never resolved as locators. No secret key/certificate or trusted/
authenticated/current/authorized Boolean is accepted in these content objects.

## Comparison and non-authorization boundary

`compare(mandate_raw, *, expectation_raw, consumer, lineage_seed, bp03_seed,
observed_at)` requires all arguments explicitly. The expectation has a distinct
encoding, one exact Lineage/BP03 consumer, an independently selected mandate Digest
and the complete independently selected binding. The API never builds it from the
requested mandate. A caller supplying its own identical expectation can obtain a
content match; that does not prove the expectation's independence or lawfulness.

The comparison checks consumer, mandate byte Digest, every binding field, both
actual supplied seed-byte Digests and the declared time window. Seeds are nonempty
opaque bytes, each at most 65,536 bytes; matching them does not establish their
identity/policy semantics or authorize either writer. Time is explicit UTC to whole
seconds with `not_before <= observed_at < not_after`; malformed dates and empty or
reversed windows fail. Caller time and declared revocation references are not an
independently trusted clock/currentness service. Leap seconds/fractions/offset forms
are outside this private profile.

`compare_writers(lineage_mandate_raw, bp03_mandate_raw, *,
lineage_expectation_raw, bp03_expectation_raw, lineage_seed, bp03_seed, observed_at)`
requires each owner's own expectation and byte-identical canonical mandate content.
Different mandates reject even if each separately matches a different expectation.
Borrowing the other writer's expectation produces a consumer mismatch. Neither
API consumes a substep or commits a fact.

Frozen `ContentComparison` / `WriterComparison` expose `content_matches` and bounded
mismatch field names, never input values. Both retain fixed `unresolved` obligations:
original designation/delegation, source/verifier authenticity, independent currentness
and actual-boundary ordering, original disclosure/applicability, exclusive claim/state
continuity, and seed semantics/owner admission. Truth-testing a comparison raises
TypeError. No authenticated-source input or authorization-success branch exists;
unknown source/currentness therefore cannot yield authorization. A later real
consumer must separately obtain and verify each original proof at its actual
boundary, not turn `content_matches` into a permission flag.

All tests use synthetic original inputs. The normal result, namespace declarations,
time checks, matching Digest, pair comparison or replay supplies no legal delegation,
Grant, OAD, CredentialGrant, claim uniqueness, initialized state or handoff. Real
authentication/currentness and actual commissioning remain blocked; global C2/U2,
C3–C7, Contract/Gate and Application qualification are not completed here.

## Planned initial Lineage seed content

[CT217](../../../../plans/CT217_LINEAGE_INITIAL_SEED_CONTENT.md) adds the private
[Lineage seed codec](lineage_seed.py) and [schema](lineage_seed.schema.json). This
is a planned payload, not an issued identity/current result, a claim receipt or a
Lineage writer. The launcher now runs mandate and both seed suites and pins
all three schemas. The original mandate schema and all authority boundaries remain.

`lineage_seed.encode(value)` / `decode(raw)` reuse the existing bounded parser,
text rules, canonical bytes and reference consistency checker. Schema references
resolve only the three already pinned local schemas; retrieval is forbidden. The seed's fixed
encoding is `veronica-initial-lineage-seed-content-jcs-v1`; its closed binding has:

- `operation = establish_initial_service_actor`, exact `writer` Lineage boundary;
- original `mandate_identity`, `installation`, `state_allocation`, `environment`
  and selected `blueprint`;
- `claim` custody/reference/idempotency and only the declared Lineage `substep`;
- complete `initial_actor` declaration and the selected direct `source_inputs`.

It contains no BP03 policy, OAD, WorkOrder, Grant, authorization/eligible/current
flag, full mandate Digest or own Digest. The mandate binds the actual seed byte
Digest; the seed binds the mandate identity/revision and shared declarations.
This one-way construction does not require a self-referential hash. Identity
reuse/non-recycling still needs its original owner; no global ledger is supplied.

`lineage_seed.compare(mandate_raw, *, expectation_raw, lineage_seed, bp03_seed,
observed_at)` first uses the original mandate comparison for the Lineage consumer,
including its complete independent expectation, actual two seed byte Digests and
window. It then compares every declared seed field with that mandate. Changing
payload bytes and coherently recomputing the outer Digest cannot conceal an actor,
installation, boundary, source/material or named-substep mismatch. An unrelated
BP03 expectation cannot provide the Lineage comparison.

The finite direct closure selects every `mandate.sources` entry whose `source`
is the actor's exact `namespace_source` or `authentication_source`, retaining the
declared order. Both roles must be covered, with all their declared material/scope
bindings; the seed list must equal that selection. Missing, extra or reordered
entries mismatch. One original source may be declared for both roles, but that
does not prove its real applicability to either. These are declared direct inputs,
not the complete lawful transitive acquisition/currentness graph.

Known direct cycles are rejected as content mismatches: selected source/material
cannot be the declared future initial BP03 policy or the not-yet-issued actor's
own identity. The checker neither guesses object meaning from arbitrary space
labels nor proves absence of all hidden dependencies. Source origin, legal reads,
independent currentness and actual boundary ordering remain unresolved.

The return type is the original frozen `ContentComparison`, with additional
`lineage_seed.*` mismatch paths and the same fixed unresolved obligations. Truth
testing still raises TypeError. Only the planned Lineage fields/direct closure
are checked by this entry alone; the joint entry below adds BP03 planned content.
Neither entry verifies either owner's real admission.
No claim substep is consumed, no store/publication/audit is written, no actor is
created or made ordinary-eligible, and content replay restores no privilege.

## Planned initial BP03 seed and joint content comparison

[CT218](../../../../plans/CT218_BP03_INITIAL_SEED_CONTENT.md) and the
[input boundary](../../../../plans/contract_foundation/BP03_INITIAL_SEED_INPUT.md)
add [bp03_seed.py](bp03_seed.py) / [schema](bp03_seed.schema.json). The closed encoding
`veronica-initial-bp03-seed-content-jcs-v1` binds operation
`establish_initial_management_policy`, the common mandate identity/installation/
allocation/environment/Blueprint, exact BP03 writer and own claim substep, initial
actor and policy, all declared source/material entries, all disclosures and actual
`lineage_payload_digest`. No full mandate/own byte Digest or committed-result field is
accepted. The policy planned Ref is a declared domain target, not the seed transport
Digest or evidence that the policy already exists. No business authority is issued.

BP03 `source_inputs` equals all `mandate.sources` in declared order, including
entries beyond Lineage's two roles. Both namespace/authentication roles must be
covered; missing/extra/reordered entries, changed material/scope or disclosure
mismatch. Known direct future-policy/unissued-actor source/material cycles mismatch.
This is the finite declared closure, not proof of the full real acquisition graph,
current lawful disclosure or absence of hidden dependencies. Action/scope strings
are exact declarations, never interpreted as executable permissions.

`bp03_seed.encode(value)` / `decode(raw)` reuse bounded canonical seed helpers.
`bp03_seed.compare(mandate_raw, *, expectation_raw, lineage_seed, bp03_seed,
observed_at)` compares BP03 planned content and the two actual byte bindings for
the BP03 consumer. It does not independently check Lineage payload semantics.
`bp03_seed.compare_writers(mandate_raw, *, lineage_expectation_raw,
bp03_expectation_raw, lineage_seed, bp03_seed, observed_at)` checks both typed
payloads against one exact mandate and each consumer's complete explicit independent
expectation. It returns the original frozen WriterComparison, retaining each
consumer's mismatches; a BP03 match cannot hide a Lineage fault.

The byte dependency is one-way: BP03 includes the Lineage payload Digest, and the
mandate includes both payload Digests. Lineage does not include the future BP03
or complete mandate Digest. This avoids self-reference but proves no authenticity,
independent selection, committed Lineage result, currentness or ordering. A future
BP03 writer must still lawfully verify the exact current committed Lineage result
before its actual write. Planned bytes cannot fill that requirement.

Common code uses the original parser/JCS/Schema/reference checks, shared field and
claim comparison, and fixed unresolved results. The original two schemas are
unchanged; BP03 references their structural definitions with only a three-schema
local registry. The launcher pins each schema, the original tools and full r34.
The original 35 tests remain, with metadata checks extended to the third schema.
Every normal/replay result retains all six unresolved obligations and rejects
truth-testing. No provider, authorization, claim use, fact/current write,
publication, Audit, closure or handoff is performed; real initialization and all
higher maturity boundaries remain open.
