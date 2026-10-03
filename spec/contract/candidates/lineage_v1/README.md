# CT02 lineage, scope and actor candidate

Unissued partial Contract candidate for static F00.1 foundations. This validates a
finite supplied fixture snapshot; it does not run a registry, authenticate a user,
issue facts, authorize operations or pass a platform Gate. No ContractRevision,
ContractManifest, AcceptanceRecord or EvidenceBundle is created.

## Authority and precise dependencies

The sole architecture authority is [accepted r26](../../../blueprint/revisions/veronica-blueprint-kernel-v1-revision-0026/README.md):

- BlueprintRevision `veronica-blueprint-kernel-v1-revision-0026`;
  Digest `sha256:2130410c3377807a2641190bd106d968df31c6a1ad19efa87cc682cdfff91bc2`.
- Owner-selected external authority `veronica-repository-owner`, record identity
  `a8edc184-1235-4ca3-b0c8-d7db8e53f2ad`, record Digest
  `sha256:e5c21c88b90275693570a47477cb40fa0614eeeabddd09223748da5a851ccde3`.

These are existing owner selections, not new trust issued by this candidate. Use
r26's strict accepted verifier with these exact expected/trusted bindings. The full
package is the authority; CT02 covers only the traced static subset below.

Read-only implementation reuse from [CT01](../identity_v1/README.md):

| Input | SHA-256 |
|---|---|
| identity_v1/validate.py | `622326375f878d6c364b3a2b1b12bed69f28ca08fb9ff6f3041a22da1259397d` |
| identity_v1/schemas/identity.schema.json | `de9ffb4d231774c3edd6581386e3d20d60a41c82bbbe81d9acc11ed52a70bdc4` |
| tools/contract/requirements.lock | `2e1b18cbfcfaa0aadfb2850db4d1879db7af9ab500a8d7af7e4c5c6dab41e166` |

The supported run.py entry verifies the exact lock and nine cached archives, then
compares the extracted runtime and installed site-packages against archive members
before importing dependencies. It rejects extra/missing/changed files, executable
startup hooks and path/link drift. Only the archive-declared runtime symlinks and
the installer's precisely checked RECORD rewrite are allowed. Declared console-script
metadata rows are enumerated; those scripts are neither imported nor executed.
The trusted host starts with -I -S -B; the verified runtime receives the same flags,
a minimal environment and the explicit verified site path. No .pth/site startup
or cwd/PYTHONPATH module discovery. Verification repeats after the child exits.
The candidate loader also verifies bounded helper bytes before executing those exact
bytes. No fixture controls a Python path/module/checker. It checks the already
admitted CPython 3.13.16/Darwin arm64/eight-package closure. A new platform, dependency
or changed input requires review; there is no online discovery or automatic install.
Reuse is for encoding mechanics only, not for CT01's synthetic note resolver.

## Surface and ownership boundary

Proposed surface `ct02.lineage-scope-actor`, proposed tier `internal_governed`, consumer
this candidate's offline Contract validators only. The JSON encoding version is
`veronica-contract-lineage-foundation-jcs-v1`, with CT01 identity CBOR v1 reused.
The scope/actor JSON bytes require this encoding version out of band; they do not
claim a versionless stable API. No issued Contract revision, durable platform schema
or third-party/public compatibility promise. Future issuance needs complete consumer,
compatibility/migration and Contract conformance work. During this repository review
the candidate is mutable; consumed CT01 and accepted r26 remain unchanged.

BusinessApplication identities are projections here, not commercial source facts.
All `ct02.fixture.*` spaces and `fixture.owner` values are synthetic. namespace_owners
supplies explicit test assertions; it is not a production namespace registry or new
writer authority. The real lineage owner remains r26's Lineage Authority; original
commercial facts remain with BusinessApplication. Service-actor governance and
authentication assertions are fixture inputs, not production decision types/issuers.

## Bidirectional source, implementation and fixture trace

Member/ADR names refer only to the selected self-contained r26 package.

| Source key / exact source | Implemented boundary | Cases and tests |
|---|---|---|
| bp00.lineage — member 00 Identity spaces / Lineage, scope, and actor foundation; ADR-BP00-001-R2; member 01 Lineage and Identity owner / writer exclusions | context nodes: exactly one typed parent per ClientApplication/Tenant/Principal/service principal. Unique canonical tuples, known owner, no retired reuse. Business projection has no parent. | lineage.json; missing/wrong parents, duplicate/retired/NFC/ordinary arity, immutable parent comparisons; case/whitespace/partition and equal-external-person tests. |
| bp00.scope — member 00 foundation; member 04 Authorization lineage and contraction | Four mutually exclusive exact-depth branches; resolve every ancestor. Contraction allows equality/deeper same-prefix scopes only. Explicit platform has no product fields. | scopes.json; every 4×4 contraction direction, exact required fields, sibling Principal, cross-Tenant/ClientApplication/BusinessApplication, principal-private widening. |
| bp00.actor — member 00 concept audit and foundation; member 04 commercial projection boundary | Three actor branches, typed identity/lineage, independent role-bound authentication assertions. Client service principal cannot forge Tenant/Principal. Veronica service actor needs an explicit governed boundary and non-widening requested scope. | actors.json; missing/extra/discriminator fields, wrong identity role/client, unresolved authentication, ungoverned actor, explicit global vs bounded service scope. |
| bp03.non-grant — member 00 negative fixtures; member 04 authorization chain and reduction-only service non-grant rule | Negative-only operation probe validates actor/scope and rejects cross-lineage or missing authorization; no positive decision, grant or side effect. | principal/service/safety actor without grant and cross-product operation cases; fabricated authorized field rejected. No BP03 decision outcome is fabricated. |
| ct02.encoding — member 11 Blueprint acceptance versus platform maturity; CT00 encoding design | Draft 2020-12 closed schema branches, exact offline registry, CT01 strict JSON/NFC/CBOR and mature JCS for scope/actor bytes. | independent known JSON/CBOR bytes, canonical fixture strings, duplicate JSON and resource limits; input hash/runtime mismatch tests. |
| ct02.context — member 00 identity/non-reuse and member 01 writer exclusions | Detached finite snapshot, complete file/case enumeration, typed parent resolution independent of list order, authentication separate from preserved identity bindings. | mutation/getter isolation, ordering, duplicate/unresolved authentication, preservation cannot restore former authentication, malformed fixture/unknown checker/network tripwire. |

ADR-BP00-002-R2 owns tier meanings; encoding a Core lineage concept does not promote
this partial surface to a public API. The preservation probe checks an existing
cohort only, not lifecycle legitimacy: absent old nodes or retired claims leave
continuity unresolved; a changed parent cannot reuse the old identity. New distinct
projections do not become a migration decision. Real import requires source
provenance and authorization under the relevant owners; none is claimed here.

## Run and relocate

The existing environment and admission are documented in
[tools/contract](../../../../tools/contract/README.md). This slice installs nothing.
From the repository root:

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/lineage_v1/run.py ct02-fixtures
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -S -B spec/contract/candidates/lineage_v1/run.py ct02-tests
```

The self-test runs all three declared fixture files and all 57 cases. Its result is
bounded artifact validation with platform_gate=false and operation_authorized=false.
The 33 unit tests exercise structural/semantic/security properties and exact errors,
including copied-tool byte corruption, startup hooks and cwd/environment shadowing;
no live service, credentials, installation or network. Malformed files/checks are never skipped.
[ENCODING.md](ENCODING.md) defines fields, limits, errors and output meanings.

No-Git relocation requires both candidate directories, the selected r26 package and
tools/contract source/lock, with the separately admitted tool tree and cached archives.
Pass --tool-root /absolute/path/to/tools/contract before the mode for a relocated
export; both source and tool locks must match the pinned hash. Modes ct01-fixtures
and ct01-tests run unchanged CT01 through the same checked runtime. Run both pairs
plus r26 strict accepted consumption. No historical package, Git object database,
cwd module discovery or remote resolver supplies current meaning. Direct candidate
startup is unsupported and rejects before importing the helper unless isolation and
no-site flags are present; use the complete bootstrap, not just those flags.

## Remaining work and risk

Static assertions cannot prove live authentication/governance/currentness, atomic
identity claims, policy, migration/deletion permission, CAS, source provenance or
operation authorization. No positive operation branch exists. Actual production
identity spaces, typed domain fact resolvers, F00 composition/manifest/surface closure,
F01-F11 and full Contract conformance/compatibility/Gate remain further work. Application
is not started by these results. CT01's admitted library/provenance and flat-CBOR risk
limits remain; this candidate does not broaden the native decoder profile.
The host /usr/bin/python3, host OS and reviewed source must already be trusted.
Pre/post byte checks detect ordinary drift, not an adversary concurrently replacing
filesystem bytes between checks and execution. Exclusive tool/source ownership is
a precondition; this is not an operating-system execution sandbox.
