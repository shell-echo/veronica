# Environment source-read interface (unissued)

This B19 machine interface encodes a selected existing `EnvironmentRevision`
reference, a principal-scoped consumer query, and an **untrusted normalized read
candidate**. It is not a source reader, Environment producer or published Contract.
The [plan](../../../../plans/CT151_ASSESSMENT_ENVIRONMENT_SOURCE_CONTRACT.md) and
[source obligations](../../../../plans/contract_foundation/SOURCE_INPUTS.md) define
its current boundaries. `source_binding.json` locks the exact accepted r29 input
and admitted generic codec/bootstrap bytes; previous candidate meaning is not input.

Run the finite offline interface tests from the repository root:

```sh
tools/contract/.venv/bin/python -I -S -B spec/contract/source_inputs/assessment_environment/run.py
```

For a relocated no-Git source export, pass `--tool-root` naming the separately
admitted original `tools/contract`. The launcher verifies admitted runtime/wheel
bytes, consumes the exact complete accepted r29 package, runs only these tests,
and rechecks tools. It never installs, downloads, provisions, dispatches or runs
a platform Witness/Gate. Tests use synthetic candidates, including deliberate
forgeries; no source service or authenticated physical observation exists here.

## Wire and phases

`protocol.schema.json` defines local JSON Schema 2020-12 types. `contract.py`
reuses the admitted strict CT01 JSON/JCS primitive; it does not copy its parser
or use that old candidate's Blueprint. Input is bounded canonical RFC8785 JSON
bytes with exact UTF-8/NFC text. Duplicate keys, alternative whitespace/BOM,
floats/booleans, implicit `current/latest/*` identities, unknown/extra fields and
unknown message kinds reject. Namespace/identity values still require real
registration and lineage verification; shape cannot establish them.

An EnvironmentRef binds type, original ENV authority, canonical version identity
(space, namespace owner, local identity, revision) and declared content Digest.
This reference codec does not define or verify full EnvironmentRevision canonical
content. It never hashes a projection as if it were that original content.
The finite scope profile carries BusinessApplication/ClientApplication/Tenant/
Principal canonical identity tuples; it does not define the platform scope union.

`Query` binds selected environment, exact scope/purpose, transport correlation ID,
phase and ordered required source references. `restricted_test_admission` cannot
contain a future admission/execution fact. `restricted_test_execution` requires
an existing `MinimumTestAdmissionDecision` reference from BP02 Test Admission
Authority and its environment binding; that binding must equal the selected
environment. Both Witness and non-Witness restricted tests use the same rule.
Actual admission content/authenticity/currentness and all other independent
execution conditions remain unproved; this is only the environment-binding seam.

`ReadCandidate` binds the complete query Digest, exact ENV issuer label,
environment/scope/purpose, the reported ENV disposition/head and per-source reports.
Changing phase, purpose, correlation ID, scope, source set or environment changes
the query Digest; old replies cannot satisfy another query. Correlation/Digest
matching is not authenticity or anti-replay proof. Identical historical candidates
can still match conditionally and never supply authoritative freshness.

The current supporting-source wire subset is ContractRevision and Application
dependency-lock/baseline/integration and DeploymentRevision, each with its original
member11 owner. Other required policy/resource/observation types are unsupported
by this wire profile; they remain mandatory where applicable, never N/A or silently
omitted. Source ordering is ascending JCS bytes. The same exact version identity
cannot appear twice or bind different Digests; distinct immutable versions do not
automatically share a global current head. A report's `reported_usable` claim means
only asserted legal consumption of that exact selected version, not newest version.
`cut_token` is an unresolved protected locator, not typed/authenticated cut proof.
Only `reported_usable` requires a nonempty locator; `unknown`, `unavailable` and
`invalidated` can carry explicit null when no cut was obtained. A gap never needs
a fabricated or historical locator to fit the wire. Shared identity/reference
definitions preserve each type's fixed space/authority and closed shape.

## Result and unresolved source obligations

`assess(query_bytes, read_bytes=None)` returns an immutable `ContractCheck`:

- malformed/unsupported wire rejects with a local `Rejection`, not a GateResult;
- missing read or reported unknown/unavailable knowledge returns `unresolved`;
- mismatched bindings/head/source set or reported revocation/drift returns `blocked`;
- all declared conditions match only as `conditional_match`.

Every result retains `assurance=unverified_source_candidate` and all explicit
remaining proof obligations. It has no source-authenticated, admission, permission,
Gate, qualification or production-success flag. These labels are local interface
check outcomes, not new platform decision enums or authoritative facts.

ENV owns its declaration/head only. Before real consumption, Application must
authenticate that original issuer and transport, resolve the full original
Environment content and actual required closure, validate each supporting type/
owner/cut with its original authority, obtain lawful current/invalidation reads
at the actual boundary, and prove namespace/lineage/purpose and all independent
admission/authorization conditions. A matching ENV head/Digest does not discharge
these checks. Even matching forged candidates or a jointly omitted true source
remain unverified. This code deliberately cannot authorize test execution.

The old `environment_v1` r27 state model remains read-only migration material.
C4 must choose its current implementation/consumer without duplicate writers;
C5 must issue the complete machine content. This interface adds no candidate
inventory entry, owner, service, dependency, package signature, storage, global
CAS rule, platform Gate or maturity acceptance.
