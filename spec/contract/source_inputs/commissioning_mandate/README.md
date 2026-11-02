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
